from datetime import datetime, timezone
from typing import List

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.medication import MedicationAdherence, MedicationSchedule
from app.schemas.medication import AdherenceCreate, MedicationScheduleCreate
from app.services.prescription_service import _parse_schedule_times


async def create_schedule(
    db: AsyncSession, patient_id, data: MedicationScheduleCreate
) -> MedicationSchedule:
    morning, afternoon, night, times = _parse_schedule_times(data.frequency)
    schedule = MedicationSchedule(
        prescription_id=data.prescription_id,
        patient_id=patient_id,
        medicine_name=data.medication_name,
        dosage=data.dosage,
        frequency=data.frequency or "once daily",
        scheduled_times=data.scheduled_times or times,
        start_date=data.start_date,
        end_date=data.end_date,
        instructions=data.instructions,
        morning=data.morning or morning,
        afternoon=data.afternoon or afternoon,
        night=data.night or night,
    )
    db.add(schedule)
    await db.commit()
    await db.refresh(schedule)
    return schedule


async def list_schedules(db: AsyncSession, patient_id) -> List[MedicationSchedule]:
    result = await db.execute(
        select(MedicationSchedule)
        .where(MedicationSchedule.patient_id == patient_id)
        .order_by(MedicationSchedule.is_active.desc(), MedicationSchedule.created_at.desc())
    )
    return result.scalars().all()


async def record_adherence(
    db: AsyncSession, data: AdherenceCreate, patient_id=None
) -> MedicationAdherence:
    result = await db.execute(
        select(MedicationSchedule).where(MedicationSchedule.id == data.schedule_id)
    )
    schedule = result.scalar_one_or_none()
    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Medication schedule not found"
        )

    now = datetime.now(timezone.utc)
    log_status = data.status or ("taken" if data.was_taken else "missed")
    adherence = MedicationAdherence(
        medication_id=schedule.id,
        patient_id=patient_id or schedule.patient_id,
        scheduled_time=data.taken_at or now,
        taken_at=(data.taken_at or now) if data.was_taken else None,
        was_taken=data.was_taken,
        status=log_status,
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
        .where(MedicationAdherence.medication_id == schedule_id)
        .order_by(MedicationAdherence.scheduled_time.desc())
    )
    return result.scalars().all()
