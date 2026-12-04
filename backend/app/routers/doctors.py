"""Doctors directory endpoints used by the React web frontend and patient app."""
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import HospitalContext, require_hospital_context
from app.schemas.doctor import DoctorCreate, DoctorOut, DoctorUpdate
from app.security.rbac import require_role
from app.services import doctor_service

router = APIRouter(prefix="/api/doctors", tags=["doctors"])


def _to_out(d) -> DoctorOut:
    return DoctorOut(
        id=d.id,
        user_id=d.user_id,
        hospital_id=d.hospital_id,
        specialisation=d.specialisation,
        license_number=d.license_number,
        is_available=d.is_available,
    )


@router.get("", response_model=List[DoctorOut])
async def list_doctors(
    current_user=Depends(require_role("patient", "hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    """
    Full doctor directory — used by patients for booking.
    Hospital staff are scoped to their own hospital's doctors.
    """
    if current_user.role == "hospital_staff":
        ctx = await require_hospital_context(current_user=current_user, db=db)
        doctors = await doctor_service.list_doctors_for_hospital(
            db, ctx.hospital_id
        )
    else:
        doctors = await doctor_service.list_all_doctors(db)
    return [_to_out(d) for d in doctors]


@router.post("", response_model=DoctorOut, status_code=201)
async def create_doctor(
    data: DoctorCreate,
    current_user=Depends(require_role("hospital_staff")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    """Hospital staff create a doctor account at their own hospital."""
    doctor = await doctor_service.create_doctor(db, ctx.hospital_id, data)
    return _to_out(doctor)


@router.put("/{doctor_id}", response_model=DoctorOut)
async def update_doctor(
    doctor_id: str,
    data: DoctorUpdate,
    current_user=Depends(require_role("hospital_staff")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    """Hospital staff update a doctor of their own hospital only."""
    doctor = await doctor_service.update_doctor(db, doctor_id, ctx.hospital_id, data)
    return _to_out(doctor)
