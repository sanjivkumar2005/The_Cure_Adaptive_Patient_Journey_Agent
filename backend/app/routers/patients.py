from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import HospitalContext, require_hospital_context
from app.schemas.patient import PatientProfileOut, PatientProfileUpdate
from app.security.rbac import require_role
from app.services import patient_service
from app.services.storage_service import upload_to_supabase_storage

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


@router.post("/me/avatar", response_model=PatientProfileOut)
async def upload_my_avatar(
    file: UploadFile,
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Empty file")
    stored = await upload_to_supabase_storage(
        bucket="avatars",
        file_bytes=file_bytes,
        filename=file.filename or "avatar.jpg",
        content_type=file.content_type or "image/jpeg",
        folder=str(current_user.id),
    )
    profile = await patient_service.get_profile(db, current_user.id)
    profile.avatar_url = stored["url"]
    await db.commit()
    await db.refresh(profile)
    return profile


@router.get("", response_model=List[PatientProfileOut])
async def list_patients(
    search: Optional[str] = Query(None),
    current_user=Depends(require_role("hospital_staff", "doctor")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    return await patient_service.list_patients(db, search=search, hospital_id=ctx.hospital_id)


@router.get("/{patient_id}/full-profile")
async def get_full_profile(
    patient_id: str,
    current_user=Depends(require_role("doctor", "hospital_staff")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    has_rel = await patient_service.has_care_relationship(db, patient_id, ctx.hospital_id)
    if not has_rel:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No care relationship with this patient at your hospital",
        )
    return await patient_service.get_full_profile(db, patient_id)


@router.get("/{patient_id}/full")
async def get_full_profile_alias(
    patient_id: str,
    current_user=Depends(require_role("doctor", "hospital_staff")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    has_rel = await patient_service.has_care_relationship(db, patient_id, ctx.hospital_id)
    if not has_rel:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No care relationship with this patient at your hospital",
        )
    return await patient_service.get_full_profile(db, patient_id)


@router.get("/{patient_id}", response_model=PatientProfileOut)
async def get_patient(
    patient_id: str,
    current_user=Depends(require_role("doctor", "hospital_staff")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    has_rel = await patient_service.has_care_relationship(db, patient_id, ctx.hospital_id)
    if not has_rel:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No care relationship with this patient at your hospital",
        )
    return await patient_service.get_profile(db, patient_id)
