import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.hospital import Hospital, HospitalStaff
from app.models.insurance import (
    Claim,
    ClaimAuditLog,
    ClaimDocument,
    ClaimPrediction,
    InsuranceCompany,
    InsuranceStaff,
    PatientInsurance,
)
from app.models.users import PatientProfile
from app.schemas.insurance import (
    ClaimCreate,
    ClaimOut,
    ClaimPredictionOut,
    PatientInsuranceOut,
)
from app.services import notification_service


async def _enrich_policies(db: AsyncSession, items: List[PatientInsurance]) -> List[PatientInsuranceOut]:
    if not items:
        return []
    pat_ids = {p.patient_id for p in items}
    comp_ids = {p.company_id for p in items}

    pat_map = {}
    if pat_ids:
        res = await db.execute(select(PatientProfile).where(PatientProfile.user_id.in_(pat_ids)))
        for pr in res.scalars().all():
            pat_map[pr.user_id] = pr

    comp_map = {}
    if comp_ids:
        res = await db.execute(select(InsuranceCompany).where(InsuranceCompany.id.in_(comp_ids)))
        for c in res.scalars().all():
            comp_map[c.id] = c.name

    out = []
    for p in items:
        pr = pat_map.get(p.patient_id)
        out.append(
            PatientInsuranceOut(
                id=str(p.id),
                patient_id=str(p.patient_id),
                company_id=str(p.company_id),
                policy_number=p.policy_number,
                coverage_type=p.policy_type,
                coverage_amount=float(p.coverage_amount) if p.coverage_amount is not None else None,
                premium_amount=float(p.premium_amount) if p.premium_amount is not None else None,
                deductible_amount=float(p.deductible_amount) if p.deductible_amount is not None else None,
                valid_from=p.start_date,
                valid_until=p.end_date,
                is_active=p.is_active,
                patient_name=pr.full_name if pr else None,
                patient_number=pr.patient_number if pr else None,
                company_name=comp_map.get(p.company_id),
            )
        )
    return out


async def _enrich_claims(db: AsyncSession, items: List[Claim]) -> List[ClaimOut]:
    if not items:
        return []
    claim_ids = [c.id for c in items]
    pat_ids = {c.patient_id for c in items if c.patient_id}
    hosp_ids = {c.hospital_id for c in items if c.hospital_id}
    comp_ids = {c.company_id for c in items if c.company_id}
    pol_ids = {c.policy_id for c in items if c.policy_id}

    pat_map = {}
    if pat_ids:
        res = await db.execute(select(PatientProfile).where(PatientProfile.user_id.in_(pat_ids)))
        for pr in res.scalars().all():
            pat_map[pr.user_id] = pr

    hosp_map = {}
    if hosp_ids:
        res = await db.execute(select(Hospital).where(Hospital.id.in_(hosp_ids)))
        for h in res.scalars().all():
            hosp_map[h.id] = h.name

    comp_map = {}
    if comp_ids:
        res = await db.execute(select(InsuranceCompany).where(InsuranceCompany.id.in_(comp_ids)))
        for co in res.scalars().all():
            comp_map[co.id] = co.name

    pol_map = {}
    if pol_ids:
        res = await db.execute(select(PatientInsurance).where(PatientInsurance.id.in_(pol_ids)))
        for po in res.scalars().all():
            pol_map[po.id] = po.policy_number

    pred_map: dict = {}
    preds_res = await db.execute(
        select(ClaimPrediction)
        .where(ClaimPrediction.claim_id.in_(claim_ids))
        .order_by(ClaimPrediction.created_at.desc())
    )
    for prd in preds_res.scalars().all():
        if prd.claim_id not in pred_map:
            pred_map[prd.claim_id] = ClaimPredictionOut(
                id=str(prd.id),
                claim_id=str(prd.claim_id),
                predicted_outcome=prd.predicted_outcome,
                is_eligible=prd.is_eligible,
                confidence=float(prd.confidence) if prd.confidence is not None else None,
                risk_level=prd.risk_level,
                risk_indicators=prd.risk_indicators or [],
                contributing_factors=prd.contributing_factors or [],
                recommended_amount=float(prd.recommended_amount) if prd.recommended_amount is not None else None,
                model_name=prd.model_name,
                created_at=prd.created_at,
            )

    out: List[ClaimOut] = []
    for c in items:
        pr = pat_map.get(c.patient_id)
        out.append(
            ClaimOut(
                id=str(c.id),
                patient_id=str(c.patient_id),
                hospital_id=str(c.hospital_id) if c.hospital_id else None,
                appointment_id=str(c.appointment_id) if c.appointment_id else None,
                prescription_id=str(c.prescription_id) if c.prescription_id else None,
                policy_id=str(c.policy_id) if c.policy_id else None,
                company_id=str(c.company_id),
                claim_number=c.claim_number,
                amount_claimed=float(c.claim_amount),
                amount_approved=float(c.amount_approved) if c.amount_approved is not None else None,
                treatment_details=c.treatment_details,
                predicted_status=c.predicted_status,
                approval_probability=float(c.approval_probability) if c.approval_probability is not None else None,
                status=c.actual_status,
                rejection_reason=c.rejection_reason,
                review_comments=c.review_comments,
                submitted_at=c.submitted_at,
                resolved_at=c.resolved_at,
                patient_name=pr.full_name if pr else None,
                patient_number=pr.patient_number if pr else None,
                hospital_name=hosp_map.get(c.hospital_id),
                company_name=comp_map.get(c.company_id),
                policy_number=pol_map.get(c.policy_id),
                latest_prediction=pred_map.get(c.id),
            )
        )
    return out


async def get_my_policies(db: AsyncSession, patient_id) -> List[PatientInsuranceOut]:
    result = await db.execute(
        select(PatientInsurance).where(PatientInsurance.patient_id == patient_id)
    )
    return await _enrich_policies(db, result.scalars().all())


async def submit_claim(
    db: AsyncSession,
    patient_id,
    data: ClaimCreate,
    submitted_by=None,
    actor_role: str = "patient",
    hospital_id=None,
) -> ClaimOut:
    company_id = data.company_id
    policy_id = data.policy_id

    if policy_id and not company_id:
        pol_res = await db.execute(select(PatientInsurance).where(PatientInsurance.id == policy_id))
        pol = pol_res.scalar_one_or_none()
        if pol:
            company_id = str(pol.company_id)

    if not policy_id:
        q = select(PatientInsurance).where(PatientInsurance.patient_id == patient_id)
        if company_id:
            q = q.where(PatientInsurance.company_id == company_id)
        pol = (await db.execute(q.order_by(PatientInsurance.is_active.desc()).limit(1))).scalar_one_or_none()
        if pol:
            policy_id = str(pol.id)
            if not company_id:
                company_id = str(pol.company_id)

    if not company_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insurance company or active policy is required to submit a claim",
        )

    claim_num = f"CLM-{str(uuid.uuid4())[:8].upper()}"
    claim = Claim(
        patient_id=patient_id,
        hospital_id=hospital_id or data.hospital_id,
        appointment_id=data.appointment_id,
        prescription_id=data.prescription_id,
        policy_id=policy_id,
        company_id=company_id,
        claim_number=claim_num,
        claim_amount=data.amount_claimed,
        treatment_details=data.treatment_details,
        actual_status="pending",
        submitted_by=submitted_by or patient_id,
    )
    db.add(claim)
    await db.flush()

    db.add(
        ClaimAuditLog(
            claim_id=claim.id,
            actor_id=submitted_by or patient_id,
            actor_role=actor_role,
            action="claim_submitted",
            previous_status=None,
            new_status="pending",
            comments=data.treatment_details or "Claim submitted.",
        )
    )
    await db.commit()
    await db.refresh(claim)

    # Notify insurance staff and patient
    try:
        staff_res = await db.execute(
            select(InsuranceStaff.user_id).where(InsuranceStaff.company_id == claim.company_id)
        )
        for (uid,) in staff_res.all():
            await notification_service.create_notification(
                db,
                user_id=uid,
                title=f"New Insurance Claim ({claim_num})",
                message=f"Claim for INR {float(claim.claim_amount):,.2f} submitted for review.",
                notif_type="insurance",
                related_entity_type="claim",
                related_entity_id=claim.id,
            )
    except Exception:
        pass

    return (await _enrich_claims(db, [claim]))[0]


async def list_claims_for_patient(db: AsyncSession, patient_id) -> List[ClaimOut]:
    result = await db.execute(
        select(Claim)
        .where(Claim.patient_id == patient_id)
        .order_by(Claim.submitted_at.desc())
    )
    return await _enrich_claims(db, result.scalars().all())


async def list_claims_for_hospital(db: AsyncSession, hospital_id) -> List[ClaimOut]:
    result = await db.execute(
        select(Claim)
        .where(Claim.hospital_id == hospital_id)
        .order_by(Claim.submitted_at.desc())
    )
    return await _enrich_claims(db, result.scalars().all())


async def list_claims_for_company(db: AsyncSession, company_id) -> List[ClaimOut]:
    result = await db.execute(
        select(Claim)
        .where(Claim.company_id == company_id)
        .order_by(Claim.submitted_at.desc())
    )
    return await _enrich_claims(db, result.scalars().all())


async def get_raw_claim_by_id(db: AsyncSession, claim_id: str) -> Claim:
    result = await db.execute(select(Claim).where(Claim.id == claim_id))
    claim = result.scalar_one_or_none()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    return claim


async def get_claim_by_id(db: AsyncSession, claim_id: str) -> ClaimOut:
    claim = await get_raw_claim_by_id(db, claim_id)
    return (await _enrich_claims(db, [claim]))[0]


async def run_claim_prediction(db: AsyncSession, claim_id: str) -> ClaimPredictionOut:
    """Run the insurance assessment agent against real claim, policy, and doc data."""
    from app.agents.insurance_agent import run_claim_assessment

    claim = await get_raw_claim_by_id(db, claim_id)
    pol = None
    if claim.policy_id:
        pol = (
            await db.execute(select(PatientInsurance).where(PatientInsurance.id == claim.policy_id))
        ).scalar_one_or_none()
    if not pol:
        pol = (
            await db.execute(
                select(PatientInsurance)
                .where(
                    PatientInsurance.patient_id == claim.patient_id,
                    PatientInsurance.company_id == claim.company_id,
                )
                .order_by(PatientInsurance.is_active.desc())
                .limit(1)
            )
        ).scalar_one_or_none()

    docs_res = await db.execute(select(ClaimDocument).where(ClaimDocument.claim_id == claim.id))
    docs = docs_res.scalars().all()

    policy_data = {
        "is_active": bool(pol.is_active) if pol else False,
        "coverage_type": pol.policy_type if pol else "none",
        "coverage_amount": float(pol.coverage_amount) if (pol and pol.coverage_amount is not None) else 0.0,
        "valid_from": pol.start_date.isoformat() if (pol and pol.start_date) else None,
        "valid_until": pol.end_date.isoformat() if (pol and pol.end_date) else None,
    }
    claim_data = {
        "amount_claimed": float(claim.claim_amount),
        "submitted_at": claim.submitted_at.isoformat() if claim.submitted_at else None,
        "treatment_details": claim.treatment_details or "",
        "documents_count": len(docs),
    }
    medical_data = {
        "treatment_details": claim.treatment_details or "Not provided",
        "document_texts": [d.ocr_text for d in docs if d.ocr_text],
    }

    result = run_claim_assessment(claim_data, policy_data, medical_data)

    # Derive structured outcome, risk level & contributing factors transparently
    predicted_outcome = "eligible" if result.is_eligible else (
        "manual_review" if "manual_review" in result.flags else "ineligible"
    )
    conf = getattr(result, "confidence", None)
    if not result.is_eligible and "policy_check_failed" in result.flags:
        risk_level = "high"
    elif conf is not None and conf >= 0.75 and not result.flags:
        risk_level = "low"
    elif conf is not None and conf >= 0.5:
        risk_level = "medium"
    else:
        risk_level = "high"

    contributing = [
        {
            "factor": "Policy Validity",
            "impact": "positive" if policy_data["is_active"] else "negative",
            "detail": f"{policy_data['coverage_type']} ({'Active' if policy_data['is_active'] else 'Inactive/Missing'})",
        },
        {
            "factor": "Claim vs Coverage Limit",
            "impact": "positive" if (policy_data["coverage_amount"] >= claim_data["amount_claimed"] > 0) else "negative",
            "detail": f"Claimed INR {claim_data['amount_claimed']:,.2f} vs Limit INR {policy_data['coverage_amount']:,.2f}",
        },
        {
            "factor": "Supporting Documentation",
            "impact": "positive" if len(docs) > 0 else "neutral",
            "detail": f"{len(docs)} supporting document(s) attached",
        },
    ]

    pred = ClaimPrediction(
        claim_id=claim.id,
        predicted_outcome=predicted_outcome,
        is_eligible=result.is_eligible,
        confidence=conf,
        risk_level=risk_level,
        risk_indicators=result.flags or result.reasons,
        contributing_factors=contributing,
        recommended_amount=result.recommended_amount,
        model_name=getattr(result, "model_name", "the-cure-claim-assessor"),
    )
    db.add(pred)

    claim.predicted_status = predicted_outcome
    if conf is not None:
        claim.approval_probability = round(float(conf) * 100.0, 2)

    await db.commit()
    await db.refresh(pred)

    return ClaimPredictionOut(
        id=str(pred.id),
        claim_id=str(pred.claim_id),
        predicted_outcome=pred.predicted_outcome,
        is_eligible=pred.is_eligible,
        confidence=float(pred.confidence) if pred.confidence is not None else None,
        risk_level=pred.risk_level,
        risk_indicators=pred.risk_indicators or [],
        contributing_factors=pred.contributing_factors or [],
        recommended_amount=float(pred.recommended_amount) if pred.recommended_amount is not None else None,
        model_name=pred.model_name,
        created_at=pred.created_at,
    )


async def update_claim_status(
    db: AsyncSession,
    claim_id: str,
    new_status: str,
    amount_approved: Optional[float] = None,
    rejection_reason: Optional[str] = None,
    review_comments: Optional[str] = None,
    actor_id=None,
    actor_role: str = "insurance_staff",
) -> ClaimOut:
    claim = await get_raw_claim_by_id(db, claim_id)
    prev_status = claim.actual_status
    claim.actual_status = new_status
    if amount_approved is not None:
        claim.amount_approved = amount_approved
    if rejection_reason is not None:
        claim.rejection_reason = rejection_reason
    if review_comments is not None:
        claim.review_comments = review_comments
    if new_status in ("approved", "rejected", "paid"):
        claim.resolved_at = datetime.now(timezone.utc)
        if actor_id:
            claim.resolved_by = actor_id

    db.add(
        ClaimAuditLog(
            claim_id=claim.id,
            actor_id=actor_id,
            actor_role=actor_role,
            action=f"status_updated_to_{new_status}",
            previous_status=prev_status,
            new_status=new_status,
            comments=review_comments or rejection_reason or f"Status updated from {prev_status} to {new_status}",
        )
    )
    await db.commit()
    await db.refresh(claim)

    # Notify patient and hospital staff
    try:
        label = new_status.replace("_", " ").title()
        msg = f"Claim {claim.claim_number or str(claim.id)[:8]} status updated to {label}."
        if rejection_reason:
            msg += f" Reason: {rejection_reason}"
        elif review_comments:
            msg += f" Note: {review_comments}"

        await notification_service.create_notification(
            db,
            user_id=claim.patient_id,
            title=f"Insurance Claim {label}",
            message=msg,
            notif_type="insurance",
            related_entity_type="claim",
            related_entity_id=claim.id,
        )
        if claim.hospital_id:
            staff_res = await db.execute(
                select(HospitalStaff.user_id).where(HospitalStaff.hospital_id == claim.hospital_id)
            )
            for (uid,) in staff_res.all():
                await notification_service.create_notification(
                    db,
                    user_id=uid,
                    title=f"Claim {label} ({claim.claim_number or str(claim.id)[:8]})",
                    message=msg,
                    notif_type="insurance",
                    related_entity_type="claim",
                    related_entity_id=claim.id,
                )
    except Exception:
        pass

    return (await _enrich_claims(db, [claim]))[0]


async def add_claim_document(
    db: AsyncSession,
    claim_id: str,
    file_path: str,
    file_type: Optional[str],
    ocr_text: Optional[str],
    file_name: Optional[str] = None,
    file_url: Optional[str] = None,
    ocr_confidence: Optional[float] = None,
    uploaded_by=None,
) -> ClaimDocument:
    doc = ClaimDocument(
        claim_id=claim_id,
        file_path=file_path,
        file_name=file_name,
        file_type=file_type,
        file_url=file_url,
        ocr_text=ocr_text,
        ocr_confidence=ocr_confidence,
        uploaded_by=uploaded_by,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    return doc
