from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.users import PatientProfile
from app.models.insurance import PatientInsurance
from app.models.journey import JourneyState
from app.schemas.patient import PatientProfileUpdate


async def get_profile(db: AsyncSession, user_id: str) -> PatientProfile:
    result = await db.execute(
        select(PatientProfile).where(PatientProfile.user_id == user_id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return profile


async def patient_ids_with_care(db: AsyncSession, hospital_id: str) -> List[str]:
    """Patient user ids that have (or had) an appointment at the given hospital."""
    from app.models.appointment import Appointment

    result = await db.execute(
        select(Appointment.patient_id)
        .where(Appointment.hospital_id == hospital_id)
        .distinct()
    )
    return [row[0] for row in result.all()]


async def has_care_relationship(
    db: AsyncSession, patient_user_id: str, hospital_id: str
) -> bool:
    """True when the patient has an appointment at the given hospital."""
    from app.models.appointment import Appointment

    result = await db.execute(
        select(Appointment.id)
        .where(
            Appointment.hospital_id == hospital_id,
            Appointment.patient_id == patient_user_id,
        )
        .limit(1)
    )
    return result.first() is not None


async def list_patients(
    db: AsyncSession,
    search: Optional[str] = None,
    hospital_id: Optional[str] = None,
) -> List[PatientProfile]:
    """List patient profiles, optionally restricted to a hospital's care set."""
    q = select(PatientProfile)
    if hospital_id is not None:
        care_ids = await patient_ids_with_care(db, hospital_id)
        if not care_ids:
            return []
        q = q.where(PatientProfile.user_id.in_(care_ids))
    if search:
        q = q.where(PatientProfile.full_name.ilike(f"%{search}%"))
    result = await db.execute(q.order_by(PatientProfile.full_name))
    return result.scalars().all()


async def update_profile(
    db: AsyncSession, user_id: str, data: PatientProfileUpdate
) -> PatientProfile:
    result = await db.execute(
        select(PatientProfile).where(PatientProfile.user_id == user_id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        # Create profile if it doesn't exist yet
        profile = PatientProfile(user_id=user_id)
        db.add(profile)

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(profile, field, value)

    await db.commit()
    await db.refresh(profile)
    return profile


async def get_full_profile(db: AsyncSession, patient_id: str) -> dict:
    result = await db.execute(
        select(PatientProfile).where(PatientProfile.user_id == patient_id)
    )
    profile = result.scalar_one_or_none()

    insurance_result = await db.execute(
        select(PatientInsurance).where(
            PatientInsurance.patient_id == patient_id,
            PatientInsurance.is_active == True,
        )
    )
    insurances = insurance_result.scalars().all()

    journey_result = await db.execute(
        select(JourneyState).where(JourneyState.patient_id == patient_id)
    )
    journey = journey_result.scalar_one_or_none()

    return {
        "profile": profile,
        "active_insurance": insurances,
        "journey": journey,
    }
