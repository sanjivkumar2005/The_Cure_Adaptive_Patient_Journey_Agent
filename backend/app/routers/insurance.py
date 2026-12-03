import uuid
from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.schemas.insurance import ClaimCreate, ClaimDocumentOut, ClaimOut, ClaimStatusUpdate, PatientInsuranceOut
from app.security.rbac import require_role
from app.services import insurance_service

router = APIRouter(prefix="/api/insurance", tags=["insurance"])


@router.get("/policies/my", response_model=List[PatientInsuranceOut])
async def my_policies(
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    return await insurance_service.get_my_policies(db, current_user.id)


@router.post("/claims", response_model=ClaimOut, status_code=201)
async def submit_claim(
    data: ClaimCreate,
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    return await insurance_service.submit_claim(db, current_user.id, data)


@router.get("/claims/my", response_model=List[ClaimOut])
async def my_claims(
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    return await insurance_service.list_claims_for_patient(db, current_user.id)


@router.get("/claims/{claim_id}", response_model=ClaimOut)
async def get_claim(
    claim_id: str,
    current_user=Depends(require_role("patient", "insurance_staff")),
    db: AsyncSession = Depends(get_db),
):
    return await insurance_service.get_claim_by_id(db, claim_id)


@router.put("/claims/{claim_id}/status", response_model=ClaimOut)
async def update_claim_status(
    claim_id: str,
    data: ClaimStatusUpdate,
    current_user=Depends(require_role("insurance_staff")),
    db: AsyncSession = Depends(get_db),
):
    return await insurance_service.update_claim_status(
        db, claim_id, data.status, data.amount_approved
    )


@router.post("/claims/{claim_id}/documents", response_model=ClaimDocumentOut, status_code=201)
async def upload_claim_document(
    claim_id: str,
    file: UploadFile,
    current_user=Depends(require_role("patient", "insurance_staff")),
    db: AsyncSession = Depends(get_db),
):
    file_bytes = await file.read()
    filename = file.filename or "document"
    suffix = Path(filename).suffix.lower()
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / f"{uuid.uuid4()}{suffix}"
    dest.write_bytes(file_bytes)

    return await insurance_service.add_claim_document(
        db, claim_id, str(dest), suffix or None, None
    )
