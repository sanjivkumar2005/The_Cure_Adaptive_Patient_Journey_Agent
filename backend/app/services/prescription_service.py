from datetime import datetime, timezone
from typing import List

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.prescription import Prescription
from app.schemas.prescription import PrescriptionCreate


async def create_prescription(
    db: AsyncSession, doctor_id: str, data: PrescriptionCreate
) -> Prescription:
    rx = Prescription(
        appointment_id=data.appointment_id,
        doctor_id=doctor_id,
        patient_id=data.patient_id,
        raw_ocr_text=data.raw_ocr_text,
        structured_data=data.structured_data,
        confidence_score=data.confidence_score,
    )
    db.add(rx)
    await db.commit()
    await db.refresh(rx)
    return rx


async def verify_prescription(db: AsyncSession, prescription_id: str) -> Prescription:
    result = await db.execute(
        select(Prescription).where(Prescription.id == prescription_id)
    )
    rx = result.scalar_one_or_none()
    if not rx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found")
    rx.is_verified = True
    rx.verified_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(rx)
    return rx


async def list_by_patient(db: AsyncSession, patient_id: str) -> List[Prescription]:
    result = await db.execute(
        select(Prescription)
        .where(Prescription.patient_id == patient_id)
        .order_by(Prescription.created_at.desc())
    )
    return result.scalars().all()


async def get_by_id(db: AsyncSession, prescription_id: str) -> Prescription:
    result = await db.execute(
        select(Prescription).where(Prescription.id == prescription_id)
    )
    rx = result.scalar_one_or_none()
    if not rx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found")
    return rx
