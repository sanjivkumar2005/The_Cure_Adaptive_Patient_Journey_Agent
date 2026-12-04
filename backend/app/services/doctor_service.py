"""Service layer for doctor directory and doctor-account management."""

from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.hospital import Doctor
from app.models.users import User
from app.schemas.doctor import DoctorCreate, DoctorUpdate
from app.security.hashing import hash_password


async def list_doctors_for_hospital(
    db: AsyncSession, hospital_id: str
) -> List[Doctor]:
    result = await db.execute(
        select(Doctor).where(Doctor.hospital_id == hospital_id)
    )
    return result.scalars().all()


async def list_all_doctors(db: AsyncSession) -> List[Doctor]:
    result = await db.execute(select(Doctor))
    return result.scalars().all()


async def create_doctor(
    db: AsyncSession, hospital_id: str, data: DoctorCreate
) -> Doctor:
    """Create a doctor user account plus Doctor row at the caller's hospital."""
    existing = await db.execute(select(User).where(User.email == data.email))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        role="doctor",
    )
    db.add(user)
    await db.flush()

    doctor = Doctor(
        user_id=user.id,
        hospital_id=hospital_id,
        specialisation=data.specialisation,
        license_number=data.license_number,
    )
    db.add(doctor)
    await db.commit()
    await db.refresh(doctor)
    return doctor


async def get_doctor_by_id(db: AsyncSession, doctor_id: str) -> Optional[Doctor]:
    result = await db.execute(select(Doctor).where(Doctor.id == doctor_id))
    return result.scalar_one_or_none()


async def update_doctor(
    db: AsyncSession, doctor_id: str, hospital_id: str, data: DoctorUpdate
) -> Doctor:
    """Update a doctor's details, only within the caller's hospital."""
    doctor = await get_doctor_by_id(db, doctor_id)
    if not doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found"
        )
    if doctor.hospital_id != hospital_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Doctor belongs to another hospital",
        )

    for field in ("specialisation", "license_number", "is_available"):
        value = getattr(data, field)
        if value is not None:
            setattr(doctor, field, value)

    await db.commit()
    await db.refresh(doctor)
    return doctor
