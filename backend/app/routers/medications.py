from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.medication import AdherenceCreate, AdherenceOut, MedicationScheduleCreate, MedicationScheduleOut
from app.security.rbac import require_role
from app.services import medication_service

router = APIRouter(prefix="/api/medications", tags=["medications"])


@router.post("/schedules", response_model=MedicationScheduleOut, status_code=201)
async def create_schedule(
    data: MedicationScheduleCreate,
    current_user=Depends(require_role("patient", "doctor")),
    db: AsyncSession = Depends(get_db),
):
    patient_id = current_user.id
    return await medication_service.create_schedule(db, patient_id, data)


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
    return await medication_service.record_adherence(db, data)


@router.get("/adherence/{schedule_id}", response_model=List[AdherenceOut])
async def get_adherence(
    schedule_id: str,
    current_user=Depends(require_role("patient", "doctor")),
    db: AsyncSession = Depends(get_db),
):
    return await medication_service.get_adherence(db, schedule_id)
