from typing import List, Optional

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.users import PatientProfile
from app.models.insurance import PatientInsurance
from app.models.journey import JourneyState
from app.schemas.patient import PatientProfileUpdate


async def get_profile(db: AsyncSession, user_id) -> PatientProfile:
    result = await db.execute(
        select(PatientProfile).where(PatientProfile.user_id == user_id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found")
    return profile


async def patient_ids_with_care(db: AsyncSession, hospital_id) -> List:
    from app.models.appointment import Appointment
    from app.models.prescription import Prescription

    appt_res = await db.execute(
        select(Appointment.patient_id)
        .where(Appointment.hospital_id == hospital_id)
        .distinct()
    )
    rx_res = await db.execute(
        select(Prescription.patient_id)
        .where(Prescription.hospital_id == hospital_id)
        .distinct()
    )
    ids = {row[0] for row in appt_res.all()} | {row[0] for row in rx_res.all()}
    return list(ids)


async def has_care_relationship(
    db: AsyncSession, patient_user_id, hospital_id
) -> bool:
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
    hospital_id=None,
) -> List[PatientProfile]:
    q = select(PatientProfile)
    if hospital_id is not None:
        care_ids = await patient_ids_with_care(db, hospital_id)
        if not care_ids:
            return []
        q = q.where(PatientProfile.user_id.in_(care_ids))
    if search:
        q = q.where(
            or_(
                PatientProfile.full_name.ilike(f"%{search}%"),
                PatientProfile.patient_number.ilike(f"%{search}%"),
                PatientProfile.phone.ilike(f"%{search}%"),
            )
        )
    result = await db.execute(q.order_by(PatientProfile.full_name))
    return result.scalars().all()


async def update_profile(
    db: AsyncSession, user_id, data: PatientProfileUpdate
) -> PatientProfile:
    result = await db.execute(
        select(PatientProfile).where(PatientProfile.user_id == user_id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        profile = PatientProfile(user_id=user_id)
        db.add(profile)

    payload = data.model_dump(exclude_none=True)
    if "gender" in payload and payload["gender"]:
        g = str(payload["gender"]).strip().lower()
        payload["gender"] = g if g in ("male", "female", "other") else "other"

    for field, value in payload.items():
        setattr(profile, field, value)

    await db.commit()
    await db.refresh(profile)
    return profile


async def get_full_profile(db: AsyncSession, patient_id) -> dict:
    result = await db.execute(
        select(PatientProfile).where(PatientProfile.user_id == patient_id)
    )
    profile = result.scalar_one_or_none()

    insurance_result = await db.execute(
        select(PatientInsurance).where(
            PatientInsurance.patient_id == patient_id,
            PatientInsurance.is_active == True,  # noqa: E712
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
