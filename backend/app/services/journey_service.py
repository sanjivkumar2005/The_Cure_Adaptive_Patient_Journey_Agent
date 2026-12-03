from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.journey import JourneyState


async def get_or_create_journey(db: AsyncSession, patient_id: str) -> JourneyState:
    result = await db.execute(
        select(JourneyState).where(JourneyState.patient_id == patient_id)
    )
    journey = result.scalar_one_or_none()
    if not journey:
        journey = JourneyState(patient_id=patient_id, current_phase="intake")
        db.add(journey)
        await db.commit()
        await db.refresh(journey)
    return journey


async def advance_phase(db: AsyncSession, patient_id: str, phase: str) -> JourneyState:
    journey = await get_or_create_journey(db, patient_id)
    journey.current_phase = phase
    await db.commit()
    await db.refresh(journey)
    return journey


async def store_agent_context(
    db: AsyncSession, patient_id: str, context: dict
) -> JourneyState:
    journey = await get_or_create_journey(db, patient_id)
    journey.agent_context = context
    await db.commit()
    await db.refresh(journey)
    return journey
