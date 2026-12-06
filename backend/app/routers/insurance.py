from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile
from fastapi import status as http_status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.dependencies import InsuranceContext, require_insurance_context, resolve_insurance_context
from app.models.insurance import Claim, ClaimAuditLog, ClaimDocument, ClaimPrediction, PatientInsurance
from app.ocr.processor import ocr_processor
from app.schemas.insurance import (
    ClaimAuditLogOut,
    ClaimCreate,
    ClaimDocumentOut,
    ClaimOut,
    ClaimPredictionOut,
    ClaimStatusUpdate,
    PatientInsuranceOut,
)
from app.security.rbac import require_role
from app.services import insurance_service
from app.services.storage_service import upload_to_supabase_storage

router = APIRouter(prefix="/api/insurance", tags=["insurance"])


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
    result = await db.execute(
        select(PatientInsurance)
        .where(PatientInsurance.company_id == ctx.company_id)
        .order_by(PatientInsurance.is_active.desc())
    )
    return await insurance_service._enrich_policies(db, result.scalars().all())


class InsuranceDashboardStats(BaseModel):
    total_claims: int
    pending_review: int
    approved_this_month: int
    rejected_this_month: int
    approved_total: int = 0
    rejected_total: int = 0
    additional_info_requested: int = 0
    total_requested_amount: float = 0.0
    total_approved_amount: float = 0.0


class ClaimStatusDistribution(BaseModel):
    status: str
    count: int


class MonthlyClaimOverview(BaseModel):
    month: str
    claims: int
    requested_amount: float
    approved_amount: float


@router.get("/dashboard/stats", response_model=InsuranceDashboardStats)
async def insurance_dashboard_stats(
    current_user=Depends(require_role("insurance_staff")),
    ctx: InsuranceContext = Depends(require_insurance_context),
    db: AsyncSession = Depends(get_db),
):
    company_id = ctx.company_id
    claims = (
        await db.execute(select(Claim).where(Claim.company_id == company_id))
    ).scalars().all()

    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    total = len(claims)
    pending = sum(1 for c in claims if c.actual_status in ("pending", "under_review", "manual_review"))
    add_info = sum(1 for c in claims if c.actual_status == "additional_info_required")
    approved_all = sum(1 for c in claims if c.actual_status in ("approved", "paid"))
    rejected_all = sum(1 for c in claims if c.actual_status == "rejected")

    def _is_this_month(dt: Optional[datetime]) -> bool:
        if not dt:
            return False
        aware = dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
        return aware >= month_start

    approved_month = sum(
        1 for c in claims if c.actual_status in ("approved", "paid") and _is_this_month(c.resolved_at)
    )
    rejected_month = sum(
        1 for c in claims if c.actual_status == "rejected" and _is_this_month(c.resolved_at)
    )

    total_req = sum(float(c.claim_amount or 0) for c in claims)
    total_app = sum(float(c.amount_approved or 0) for c in claims if c.actual_status in ("approved", "paid"))

    return InsuranceDashboardStats(
        total_claims=total,
        pending_review=pending,
        approved_this_month=approved_month,
        rejected_this_month=rejected_month,
        approved_total=approved_all,
        rejected_total=rejected_all,
        additional_info_requested=add_info,
        total_requested_amount=round(total_req, 2),
        total_approved_amount=round(total_app, 2),
    )


@router.get("/dashboard/claim-distribution", response_model=List[ClaimStatusDistribution])
async def claim_distribution(
    current_user=Depends(require_role("insurance_staff")),
    ctx: InsuranceContext = Depends(require_insurance_context),
    db: AsyncSession = Depends(get_db),
):
    q = (
        select(Claim.actual_status, func.count().label("count"))
        .where(Claim.company_id == ctx.company_id)
        .group_by(Claim.actual_status)
    )
    result = await db.execute(q)
    return [ClaimStatusDistribution(status=row[0], count=row[1]) for row in result.all()]


@router.get("/dashboard/monthly", response_model=List[MonthlyClaimOverview])
async def monthly_claims_overview(
    current_user=Depends(require_role("insurance_staff")),
    ctx: InsuranceContext = Depends(require_insurance_context),
    db: AsyncSession = Depends(get_db),
):
    claims = (
        await db.execute(select(Claim).where(Claim.company_id == ctx.company_id))
    ).scalars().all()
    now = datetime.now(timezone.utc)
    buckets: dict[str, dict] = {}
    for offset in range(5, -1, -1):
        m_dt = (now.replace(day=1) - timedelta(days=offset * 28)).replace(day=1)
        buckets[m_dt.strftime("%b %Y")] = {"claims": 0, "req": 0.0, "app": 0.0}

    for c in claims:
        if c.submitted_at:
            key = c.submitted_at.strftime("%b %Y")
            if key in buckets:
                buckets[key]["claims"] += 1
                buckets[key]["req"] += float(c.claim_amount or 0)
                if c.actual_status in ("approved", "paid"):
                    buckets[key]["app"] += float(c.amount_approved or 0)

    return [
        MonthlyClaimOverview(
            month=k.split(" ")[0],
            claims=v["claims"],
            requested_amount=round(v["req"], 2),
            approved_amount=round(v["app"], 2),
        )
        for k, v in buckets.items()
    ]


@router.post("/claims", response_model=ClaimOut, status_code=201)
async def submit_claim(
    data: ClaimCreate,
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    return await insurance_service.submit_claim(
        db, current_user.id, data, submitted_by=current_user.id, actor_role="patient"
    )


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
    q = select(Claim).where(Claim.company_id == ctx.company_id)
    if status:
        q = q.where(Claim.actual_status == status)
    if sort == "asc":
        q = q.order_by(Claim.submitted_at.asc())
    else:
        q = q.order_by(Claim.submitted_at.desc())
    if limit:
        q = q.limit(limit)

    result = await db.execute(q)
    return await insurance_service._enrich_claims(db, result.scalars().all())


@router.get("/claims/{claim_id}", response_model=ClaimOut)
async def get_claim(
    claim_id: str,
    current_user=Depends(require_role("patient", "insurance_staff", "hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    claim = await insurance_service.get_raw_claim_by_id(db, claim_id)

    if current_user.role == "patient":
        if str(claim.patient_id) != str(current_user.id):
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Cannot access another patient's claim",
            )
    elif current_user.role == "hospital_staff":
        from app.dependencies import resolve_hospital_context
        hctx = await resolve_hospital_context(db, current_user)
        if hctx is None or str(claim.hospital_id) != str(hctx.hospital_id):
            raise HTTPException(status_code=http_status.HTTP_403_FORBIDDEN, detail="Claim belongs to another hospital")
    else:
        ctx = await resolve_insurance_context(db, current_user)
        if ctx is None or str(claim.company_id) != str(ctx.company_id):
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Claim belongs to another company" if ctx else "No insurance company linkage for this account",
            )
    return await insurance_service.get_claim_by_id(db, claim_id)


@router.post("/claims/{claim_id}/predict", response_model=ClaimPredictionOut)
async def predict_claim(
    claim_id: str,
    current_user=Depends(require_role("insurance_staff", "hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    claim = await insurance_service.get_raw_claim_by_id(db, claim_id)
    if current_user.role == "insurance_staff":
        ctx = await resolve_insurance_context(db, current_user)
        if ctx is None or str(claim.company_id) != str(ctx.company_id):
            raise HTTPException(status_code=http_status.HTTP_403_FORBIDDEN, detail="Claim belongs to another company")
    else:
        from app.dependencies import resolve_hospital_context
        hctx = await resolve_hospital_context(db, current_user)
        if hctx is None or str(claim.hospital_id) != str(hctx.hospital_id):
            raise HTTPException(status_code=http_status.HTTP_403_FORBIDDEN, detail="Claim belongs to another hospital")
    return await insurance_service.run_claim_prediction(db, claim_id)


@router.get("/claims/{claim_id}/predictions", response_model=List[ClaimPredictionOut])
async def list_claim_predictions(
    claim_id: str,
    current_user=Depends(require_role("insurance_staff", "hospital_staff", "patient")),
    db: AsyncSession = Depends(get_db),
):
    await get_claim(claim_id=claim_id, current_user=current_user, db=db)
    res = await db.execute(
        select(ClaimPrediction)
        .where(ClaimPrediction.claim_id == claim_id)
        .order_by(ClaimPrediction.created_at.desc())
    )
    return res.scalars().all()


@router.get("/claims/{claim_id}/audit-logs", response_model=List[ClaimAuditLogOut])
async def list_claim_audit_logs(
    claim_id: str,
    current_user=Depends(require_role("insurance_staff", "hospital_staff", "patient")),
    db: AsyncSession = Depends(get_db),
):
    await get_claim(claim_id=claim_id, current_user=current_user, db=db)
    res = await db.execute(
        select(ClaimAuditLog)
        .where(ClaimAuditLog.claim_id == claim_id)
        .order_by(ClaimAuditLog.created_at.desc())
    )
    return res.scalars().all()


@router.put("/claims/{claim_id}/status", response_model=ClaimOut)
async def update_claim_status(
    claim_id: str,
    data: ClaimStatusUpdate,
    current_user=Depends(require_role("insurance_staff")),
    ctx: InsuranceContext = Depends(require_insurance_context),
    db: AsyncSession = Depends(get_db),
):
    claim = await insurance_service.get_raw_claim_by_id(db, claim_id)
    if str(claim.company_id) != str(ctx.company_id):
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="Claim belongs to another company",
        )
    return await insurance_service.update_claim_status(
        db,
        claim_id,
        data.status,
        amount_approved=data.amount_approved,
        rejection_reason=data.rejection_reason,
        review_comments=data.review_comments,
        actor_id=current_user.id,
        actor_role=current_user.role,
    )


@router.get("/claims/{claim_id}/documents", response_model=List[ClaimDocumentOut])
async def list_claim_documents(
    claim_id: str,
    current_user=Depends(require_role("patient", "insurance_staff", "hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    await get_claim(claim_id=claim_id, current_user=current_user, db=db)
    result = await db.execute(
        select(ClaimDocument).where(ClaimDocument.claim_id == claim_id).order_by(ClaimDocument.uploaded_at.desc())
    )
    return result.scalars().all()


@router.post("/claims/{claim_id}/documents", response_model=ClaimDocumentOut, status_code=201)
async def upload_claim_document(
    claim_id: str,
    file: UploadFile,
    current_user=Depends(require_role("patient", "insurance_staff", "hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    await get_claim(claim_id=claim_id, current_user=current_user, db=db)

    file_bytes = await file.read()
    filename = file.filename or "document.png"
    try:
        ocr_processor.validate_file(filename, file_bytes, settings.MAX_FILE_SIZE_MB)
    except ValueError as exc:
        raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail=str(exc))

    suffix = Path(filename).suffix.lower()
    stored = await upload_to_supabase_storage(
        bucket="claim-documents",
        file_bytes=file_bytes,
        filename=filename,
        content_type=file.content_type or "application/octet-stream",
        folder=claim_id,
    )

    ocr_text = None
    ocr_conf = None
    try:
        if suffix == ".pdf":
            pages = ocr_processor.extract_from_pdf(file_bytes)
            if pages:
                ocr_text = "\n".join(p.raw_text for p in pages)
                ocr_conf = pages[0].overall_confidence
        else:
            res = ocr_processor.extract_from_image(file_bytes, file.content_type or "image/png")
            ocr_text = res.raw_text
            ocr_conf = res.overall_confidence
    except Exception:
        pass

    return await insurance_service.add_claim_document(
        db,
        claim_id,
        stored["storage_path"],
        suffix or None,
        ocr_text,
        file_name=filename,
        file_url=stored["url"],
        ocr_confidence=ocr_conf,
        uploaded_by=current_user.id,
    )
