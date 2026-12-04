import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile
from fastapi import status as http_status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.dependencies import InsuranceContext, require_insurance_context, get_current_user
from app.models.insurance import Claim, ClaimDocument, PatientInsurance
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
    current_user=Depends(require_role("insurance_staff")),
    ctx: InsuranceContext = Depends(require_insurance_context),
    db: AsyncSession = Depends(get_db),
):
    """Company-scoped policy list — insurance staff only, fail closed."""
    result = await db.execute(
        select(PatientInsurance)
        .where(PatientInsurance.company_id == ctx.company_id)
        .order_by(PatientInsurance.is_active.desc())
    )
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
    ctx: InsuranceContext = Depends(require_insurance_context),
    db: AsyncSession = Depends(get_db),
):
    company_id = ctx.company_id

    total = (
        await db.execute(
            select(func.count()).select_from(Claim).where(Claim.company_id == company_id)
        )
    ).scalar() or 0

    pending = (
        await db.execute(
            select(func.count()).select_from(Claim).where(
                Claim.company_id == company_id,
                Claim.status.in_(["pending", "under_review"]),
            )
        )
    ).scalar() or 0

    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    approved = (
        await db.execute(
            select(func.count()).select_from(Claim).where(
                Claim.company_id == company_id,
                Claim.status == "approved",
                Claim.resolved_at >= month_start,
            )
        )
    ).scalar() or 0

    rejected = (
        await db.execute(
            select(func.count()).select_from(Claim).where(
                Claim.company_id == company_id,
                Claim.status == "rejected",
                Claim.resolved_at >= month_start,
            )
        )
    ).scalar() or 0

    return InsuranceDashboardStats(
        total_claims=total,
        pending_review=pending,
        approved_this_month=approved,
        rejected_this_month=rejected,
    )


@router.get("/dashboard/claim-distribution", response_model=List[ClaimStatusDistribution])
async def claim_distribution(
    current_user=Depends(require_role("insurance_staff")),
    ctx: InsuranceContext = Depends(require_insurance_context),
    db: AsyncSession = Depends(get_db),
):
    q = (
        select(Claim.status, func.count().label("count"))
        .where(Claim.company_id == ctx.company_id)
        .group_by(Claim.status)
    )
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
    ctx: InsuranceContext = Depends(require_insurance_context),
    db: AsyncSession = Depends(get_db),
):
    """Company-scoped claims list — always filtered by ctx.company_id (fail closed)."""
    q = select(Claim).where(Claim.company_id == ctx.company_id)
    if status:
        q = q.where(Claim.status == status)
    if sort == "asc":
        q = q.order_by(Claim.submitted_at.asc())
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
    claim = await insurance_service.get_claim_by_id(db, claim_id)

    if current_user.role == "patient":
        if claim.patient_id != current_user.id:
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Cannot access another patient's claim",
            )
        return claim

    # insurance_staff: must resolve context and verify company match
    from app.dependencies import resolve_insurance_context
    ctx = await resolve_insurance_context(db, current_user)
    if ctx is None or claim.company_id != ctx.company_id:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="Claim belongs to another company" if ctx else "No insurance company linkage for this account",
        )
    return claim


@router.put("/claims/{claim_id}/status", response_model=ClaimOut)
async def update_claim_status(
    claim_id: str,
    data: ClaimStatusUpdate,
    current_user=Depends(require_role("insurance_staff")),
    ctx: InsuranceContext = Depends(require_insurance_context),
    db: AsyncSession = Depends(get_db),
):
    claim = await insurance_service.get_claim_by_id(db, claim_id)
    if claim.company_id != ctx.company_id:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="Claim belongs to another company",
        )
    return await insurance_service.update_claim_status(
        db, claim_id, data.status, data.amount_approved
    )


@router.get("/claims/{claim_id}/documents", response_model=List[ClaimDocumentOut])
async def list_claim_documents(
    claim_id: str,
    current_user=Depends(require_role("patient", "insurance_staff")),
    db: AsyncSession = Depends(get_db),
):
    claim = await insurance_service.get_claim_by_id(db, claim_id)

    if current_user.role == "patient":
        if claim.patient_id != current_user.id:
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Cannot access another patient's claim documents",
            )
    else:
        from app.dependencies import resolve_insurance_context
        ctx = await resolve_insurance_context(db, current_user)
        if ctx is None or claim.company_id != ctx.company_id:
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Claim belongs to another company" if ctx else "No insurance company linkage for this account",
            )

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
    claim = await insurance_service.get_claim_by_id(db, claim_id)

    if current_user.role == "patient":
        if claim.patient_id != current_user.id:
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Cannot upload to another patient's claim",
            )
    else:
        from app.dependencies import resolve_insurance_context
        ctx = await resolve_insurance_context(db, current_user)
        if ctx is None or claim.company_id != ctx.company_id:
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Claim belongs to another company" if ctx else "No insurance company linkage for this account",
            )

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
