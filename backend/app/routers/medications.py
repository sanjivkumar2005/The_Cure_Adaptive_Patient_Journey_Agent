from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.medication_agent import answer_side_effect_question
from app.database import get_db
from app.schemas.medication import (
    AdherenceCreate,
    AdherenceOut,
    MedicationScheduleCreate,
    MedicationScheduleOut,
    SideEffectAnswer,
    SideEffectQuestion,
)
from app.security.rbac import require_role
from app.services import medication_service

router = APIRouter(prefix="/api/medications", tags=["medications"])


@router.post("/schedules", response_model=MedicationScheduleOut, status_code=201)
async def create_schedule(
    data: MedicationScheduleCreate,
    current_user=Depends(require_role("patient", "doctor")),
    db: AsyncSession = Depends(get_db),
):
    return await medication_service.create_schedule(db, current_user.id, data)


@router.get("/schedules/my", response_model=List[MedicationScheduleOut])
async def my_schedules(
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    return await medication_service.list_schedules(db, current_user.id)


@router.post("/adherence", response_model=AdherenceOut, status_code=201)
async def record_adherence(
    data: AdherenceCreate,
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    return await medication_service.record_adherence(db, data, patient_id=current_user.id)


@router.get("/adherence/{schedule_id}", response_model=List[AdherenceOut])
async def get_adherence(
    schedule_id: str,
    current_user=Depends(require_role("patient", "doctor")),
    db: AsyncSession = Depends(get_db),
):
    return await medication_service.get_adherence(db, schedule_id)


@router.post("/side-effects", response_model=SideEffectAnswer)
async def ask_side_effects(
    data: SideEffectQuestion,
    current_user=Depends(require_role("patient")),
):
    res = answer_side_effect_question(
        medication_name=data.medication_name,
        question=data.question,
        language=data.language,
    )
    return SideEffectAnswer(**res)
