from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status as http_status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import resolve_hospital_context, get_current_user
from app.schemas.appointment import AppointmentCreate, AppointmentOut, AppointmentStatusUpdate
from app.security.rbac import require_role
from app.services import appointment_service

router = APIRouter(prefix="/api/appointments", tags=["appointments"])


@router.post("", response_model=AppointmentOut, status_code=201)
async def create_appointment(
    data: AppointmentCreate,
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    return await appointment_service.create(db, current_user.id, data)


@router.get("/my", response_model=List[AppointmentOut])
async def my_appointments(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role == "patient":
        return await appointment_service.list_for_patient(db, current_user.id)
    elif current_user.role == "doctor":
        return await appointment_service.list_for_doctor(db, current_user.id)
    else:
        return []


@router.get("", response_model=List[AppointmentOut])
async def list_appointments(
    status: Optional[str] = Query(None),
    patient_id: Optional[str] = Query(None),
    limit: Optional[int] = Query(None),
    sort: Optional[str] = Query(None),
    current_user=Depends(require_role("hospital_staff", "doctor")),
    db: AsyncSession = Depends(get_db),
):
    """Scoped appointment list: hospital staff see only their hospital's
    appointments; doctors see only their own appointments."""
    ctx = await resolve_hospital_context(db, current_user)
    if ctx is None:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="No hospital linkage for this account",
        )

    if current_user.role == "hospital_staff":
        return await appointment_service.list_for_hospital(
            db,
            hospital_id=ctx.hospital_id,
            status=status,
            patient_id=patient_id,
            limit=limit,
            sort=sort,
        )
    else:
        # doctor
        return await appointment_service.list_for_doctor_filtered(
            db,
            doctor_user_id=current_user.id,
            status=status,
            patient_id=patient_id,
            limit=limit,
            sort=sort,
        )


@router.get("/{appointment_id}", response_model=AppointmentOut)
async def get_appointment(
    appointment_id: str,
    current_user=Depends(require_role("hospital_staff", "doctor", "patient")),
    db: AsyncSession = Depends(get_db),
):
    appt = await appointment_service.get_by_id(db, appointment_id)

    if current_user.role == "patient":
        if appt.patient_id != current_user.id:
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Cannot access another patient's appointment",
            )
        return appt

    # hospital_staff or doctor — resolve their context
    ctx = await resolve_hospital_context(db, current_user)
    if ctx is None:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="No hospital linkage for this account",
        )

    if current_user.role == "hospital_staff":
        if appt.hospital_id != ctx.hospital_id:
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Appointment belongs to another hospital",
            )
    else:
        # doctor: own appointment or appointment at their hospital
        if appt.doctor_id != current_user.id and appt.hospital_id != ctx.hospital_id:
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Appointment belongs to another hospital",
            )

    return appt


@router.put("/{appointment_id}/status", response_model=AppointmentOut)
async def update_status(
    appointment_id: str,
    data: AppointmentStatusUpdate,
    current_user=Depends(require_role("doctor", "hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    appt = await appointment_service.get_by_id(db, appointment_id)

    ctx = await resolve_hospital_context(db, current_user)
    if ctx is None:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="No hospital linkage for this account",
        )

    if current_user.role == "hospital_staff":
        if appt.hospital_id != ctx.hospital_id:
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Appointment belongs to another hospital",
            )
    else:
        # doctor: own appointment or appointment at their hospital
        if appt.doctor_id != current_user.id and appt.hospital_id != ctx.hospital_id:
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Appointment belongs to another hospital",
            )

    return await appointment_service.update_status(db, appointment_id, data)


@router.delete("/{appointment_id}", status_code=204)
async def cancel_appointment(
    appointment_id: str,
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    await appointment_service.cancel(db, appointment_id, current_user.id)
