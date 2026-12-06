"""Doctors directory & management endpoints used by React web and Flutter patient app."""

from datetime import date
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import HospitalContext, get_current_user, require_hospital_context
from app.schemas.doctor import (
    DoctorAvailabilitySlotIn,
    DoctorAvailabilitySlotOut,
    DoctorCreate,
    DoctorOut,
    DoctorUpdate,
)
from app.security.rbac import require_role
from app.services import doctor_service

router = APIRouter(prefix="/api/doctors", tags=["doctors"])


class DoctorStatusPatch(BaseModel):
    is_active: bool


@router.get("", response_model=List[DoctorOut])
async def list_doctors(
    search: Optional[str] = Query(None),
    specialisation: Optional[str] = Query(None),
    hospital_id: Optional[str] = Query(None),
    city: Optional[str] = Query(None),
    active_only: Optional[bool] = Query(None),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role == "hospital_staff" and not hospital_id:
        ctx = await require_hospital_context(current_user=current_user, db=db)
        return await doctor_service.list_doctors_for_hospital(
            db,
            ctx.hospital_id,
            search=search,
            specialisation=specialisation,
            active_only=active_only,
        )
    # Patients always only see active/available doctors unless explicitly staff
    only_active = True if current_user.role == "patient" else (active_only if active_only is not None else True)
    return await doctor_service.list_all_doctors(
        db,
        search=search,
        specialisation=specialisation,
        hospital_id=hospital_id,
        city=city,
        active_only=only_active,
    )


@router.get("/{doctor_id}", response_model=DoctorOut)
async def get_doctor_detail(
    doctor_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await doctor_service.get_doctor_detail(db, doctor_id)


@router.get("/{doctor_id}/availability", response_model=List[DoctorAvailabilitySlotOut])
async def get_doctor_availability(
    doctor_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await doctor_service.get_doctor_availability(db, doctor_id)


@router.put("/{doctor_id}/availability", response_model=List[DoctorAvailabilitySlotOut])
async def update_doctor_availability(
    doctor_id: str,
    slots: List[DoctorAvailabilitySlotIn],
    current_user=Depends(require_role("hospital_staff")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    return await doctor_service.replace_doctor_availability(db, doctor_id, ctx.hospital_id, slots)


@router.get("/{doctor_id}/slots")
async def get_bookable_slots(
    doctor_id: str,
    date_str: str = Query(..., alias="date"),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    try:
        target = date.fromisoformat(date_str)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid date format (expected YYYY-MM-DD)")
    slots = await doctor_service.get_bookable_slots(db, doctor_id, target)
    return {"doctor_id": doctor_id, "date": date_str, "slots": slots}


@router.post("", response_model=DoctorOut, status_code=201)
async def create_doctor(
    data: DoctorCreate,
    current_user=Depends(require_role("hospital_staff")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    return await doctor_service.create_doctor(db, ctx.hospital_id, data)


@router.put("/{doctor_id}", response_model=DoctorOut)
async def update_doctor(
    doctor_id: str,
    data: DoctorUpdate,
    current_user=Depends(require_role("hospital_staff")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    return await doctor_service.update_doctor(db, doctor_id, ctx.hospital_id, data)


@router.patch("/{doctor_id}/status", response_model=DoctorOut)
async def toggle_doctor_status(
    doctor_id: str,
    body: DoctorStatusPatch,
    current_user=Depends(require_role("hospital_staff")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    return await doctor_service.set_doctor_status(db, doctor_id, ctx.hospital_id, body.is_active)


@router.delete("/{doctor_id}", response_model=DoctorOut)
async def archive_doctor(
    doctor_id: str,
    current_user=Depends(require_role("hospital_staff")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    """Safely archive/deactivate a doctor without breaking historical appointments."""
    return await doctor_service.set_doctor_status(db, doctor_id, ctx.hospital_id, False)
