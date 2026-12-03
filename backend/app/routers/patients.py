from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.schemas.patient import PatientProfileOut, PatientProfileUpdate
from app.security.rbac import require_role
from app.services import patient_service

router = APIRouter(prefix="/api/patients", tags=["patients"])


@router.get("/me", response_model=PatientProfileOut)
async def get_my_profile(
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    return await patient_service.get_profile(db, current_user.id)


@router.put("/me", response_model=PatientProfileOut)
async def update_my_profile(
    data: PatientProfileUpdate,
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    return await patient_service.update_profile(db, current_user.id, data)


@router.get("/{patient_id}", response_model=PatientProfileOut)
async def get_patient(
    patient_id: str,
    current_user=Depends(require_role("doctor", "hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    return await patient_service.get_profile(db, patient_id)


@router.get("/{patient_id}/full-profile")
async def get_full_profile(
    patient_id: str,
    current_user=Depends(require_role("doctor", "hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    return await patient_service.get_full_profile(db, patient_id)
