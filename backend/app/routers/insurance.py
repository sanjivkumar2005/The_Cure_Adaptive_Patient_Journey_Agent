import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.models.insurance import Claim, ClaimDocument, InsuranceStaff, PatientInsurance
from app.schemas.insurance import ClaimCreate, ClaimDocumentOut, ClaimOut, ClaimStatusUpdate, PatientInsuranceOut
from app.security.rbac import require_role
from app.services import insurance_service

router = APIRouter(prefix="/api/insurance", tags=["insurance"])


# ── Patient-facing policy endpoints ─────────────────────────────────────────

@router.get("/policies/my", response_model=List[PatientInsuranceOut])
async def my_policies(
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    return await insurance_service.get_my_policies(db, current_user.id)


@router.get("/policies", response_model=List[PatientInsuranceOut])
async def list_all_policies(
    current_user=Depends(require_role("insurance_staff", "hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    """All policies — for insurance staff dashboard."""
    result = await db.execute(select(PatientInsurance).order_by(PatientInsurance.is_active.desc()))
    return result.scalars().all()


# ── Insurance dashboard ──────────────────────────────────────────────────────

class InsuranceDashboardStats(BaseModel):
    total_claims: int
    pending_review: int
    approved_this_month: int
    rejected_this_month: int


class ClaimStatusDistribution(BaseModel):
    status: str
    count: int


@router.get("/dashboard/stats", response_model=InsuranceDashboardStats)
async def insurance_dashboard_stats(
    current_user=Depends(require_role("insurance_staff")),
    db: AsyncSession = Depends(get_db),
):
    # Resolve the company_id of this staff member
    staff_result = await db.execute(
        select(InsuranceStaff).where(InsuranceStaff.user_id == current_user.id)
    )
    staff = staff_result.scalar_one_or_none()
    company_id = staff.company_id if staff else None

    base_q = select(func.count()).select_from(Claim)
    if company_id:
        base_q = base_q.where(Claim.company_id == company_id)

    total = (await db.execute(base_q)).scalar() or 0

    pending_q = select(func.count()).select_from(Claim).where(
        Claim.status.in_(["pending", "under_review"])
    )
    if company_id:
        pending_q = pending_q.where(Claim.company_id == company_id)
    pending = (await db.execute(pending_q)).scalar() or 0

    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    approved_q = select(func.count()).select_from(Claim).where(
        Claim.status == "approved",
        Claim.resolved_at >= month_start,
    )
    if company_id:
        approved_q = approved_q.where(Claim.company_id == company_id)
    approved = (await db.execute(approved_q)).scalar() or 0

    rejected_q = select(func.count()).select_from(Claim).where(
        Claim.status == "rejected",
        Claim.resolved_at >= month_start,
    )
    if company_id:
        rejected_q = rejected_q.where(Claim.company_id == company_id)
    rejected = (await db.execute(rejected_q)).scalar() or 0

    return InsuranceDashboardStats(
        total_claims=total,
        pending_review=pending,
        approved_this_month=approved,
        rejected_this_month=rejected,
    )


@router.get("/dashboard/claim-distribution", response_model=List[ClaimStatusDistribution])
async def claim_distribution(
    current_user=Depends(require_role("insurance_staff")),
    db: AsyncSession = Depends(get_db),
):
    staff_result = await db.execute(
        select(InsuranceStaff).where(InsuranceStaff.user_id == current_user.id)
    )
    staff = staff_result.scalar_one_or_none()
    company_id = staff.company_id if staff else None

    q = select(Claim.status, func.count().label("count")).group_by(Claim.status)
    if company_id:
        q = q.where(Claim.company_id == company_id)
    result = await db.execute(q)
    rows = result.all()
    return [ClaimStatusDistribution(status=row[0], count=row[1]) for row in rows]


# ── Claims ───────────────────────────────────────────────────────────────────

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


@router.get("/claims", response_model=List[ClaimOut])
async def list_all_claims(
    status: Optional[str] = Query(None),
    limit: Optional[int] = Query(None),
    sort: Optional[str] = Query(None),
    current_user=Depends(require_role("insurance_staff")),
    db: AsyncSession = Depends(get_db),
):
    """All claims for the insurance company (insurance staff view)."""
    staff_result = await db.execute(
        select(InsuranceStaff).where(InsuranceStaff.user_id == current_user.id)
    )
    staff = staff_result.scalar_one_or_none()
    company_id = staff.company_id if staff else None

    q = select(Claim)
    if company_id:
        q = q.where(Claim.company_id == company_id)
    if status:
        q = q.where(Claim.status == status)
    if sort == "desc":
        q = q.order_by(Claim.submitted_at.desc())
    else:
        q = q.order_by(Claim.submitted_at.desc())
    if limit:
        q = q.limit(limit)

    result = await db.execute(q)
    return result.scalars().all()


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


@router.get("/claims/{claim_id}/documents", response_model=List[ClaimDocumentOut])
async def list_claim_documents(
    claim_id: str,
    current_user=Depends(require_role("patient", "insurance_staff")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ClaimDocument).where(ClaimDocument.claim_id == claim_id)
    )
    return result.scalars().all()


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
