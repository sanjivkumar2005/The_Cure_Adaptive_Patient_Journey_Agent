"""Doctors list endpoint used by the React web frontend."""
from typing import List

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.hospital import Doctor
from app.security.rbac import require_role

router = APIRouter(prefix="/api/doctors", tags=["doctors"])


class DoctorOut(BaseModel):
    id: str
    user_id: str
    hospital_id: str | None
    specialisation: str | None
    license_number: str | None
    is_available: bool


@router.get("", response_model=List[DoctorOut])
async def list_doctors(
    current_user=Depends(require_role("hospital_staff", "patient")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Doctor))
    doctors = result.scalars().all()
    return [
        DoctorOut(
            id=d.id,
            user_id=d.user_id,
            hospital_id=d.hospital_id,
            specialisation=d.specialisation,
            license_number=d.license_number,
            is_available=d.is_available,
        )
        for d in doctors
    ]
