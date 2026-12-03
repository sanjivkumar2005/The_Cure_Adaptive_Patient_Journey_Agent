from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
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
    elif current_user.role in ("doctor",):
        return await appointment_service.list_for_doctor(db, current_user.id)
    else:
        return []


@router.put("/{appointment_id}/status", response_model=AppointmentOut)
async def update_status(
    appointment_id: str,
    data: AppointmentStatusUpdate,
    current_user=Depends(require_role("doctor", "hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    return await appointment_service.update_status(db, appointment_id, data)


@router.delete("/{appointment_id}", status_code=204)
async def cancel_appointment(
    appointment_id: str,
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    await appointment_service.cancel(db, appointment_id, current_user.id)
