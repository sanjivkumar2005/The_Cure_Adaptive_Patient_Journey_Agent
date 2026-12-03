from typing import List

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.medication import MedicationAdherence, MedicationSchedule
from app.schemas.medication import AdherenceCreate, MedicationScheduleCreate


async def create_schedule(
    db: AsyncSession, patient_id: str, data: MedicationScheduleCreate
) -> MedicationSchedule:
    schedule = MedicationSchedule(
        prescription_id=data.prescription_id,
        patient_id=patient_id,
        medication_name=data.medication_name,
        dosage=data.dosage,
        frequency=data.frequency,
        start_date=data.start_date,
        end_date=data.end_date,
    )
    db.add(schedule)
    await db.commit()
    await db.refresh(schedule)
    return schedule


async def list_schedules(db: AsyncSession, patient_id: str) -> List[MedicationSchedule]:
    result = await db.execute(
        select(MedicationSchedule)
        .where(MedicationSchedule.patient_id == patient_id)
        .order_by(MedicationSchedule.created_at.desc())
    )
    return result.scalars().all()


async def record_adherence(
    db: AsyncSession, data: AdherenceCreate
) -> MedicationAdherence:
    # Verify schedule exists
    result = await db.execute(
        select(MedicationSchedule).where(MedicationSchedule.id == data.schedule_id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Medication schedule not found"
        )

    adherence = MedicationAdherence(
        schedule_id=data.schedule_id,
        taken_at=data.taken_at,
        was_taken=data.was_taken,
        notes=data.notes,
    )
    db.add(adherence)
    await db.commit()
    await db.refresh(adherence)
    return adherence


async def get_adherence(
    db: AsyncSession, schedule_id: str
) -> List[MedicationAdherence]:
    result = await db.execute(
        select(MedicationAdherence)
        .where(MedicationAdherence.schedule_id == schedule_id)
        .order_by(MedicationAdherence.taken_at.desc())
    )
    return result.scalars().all()
