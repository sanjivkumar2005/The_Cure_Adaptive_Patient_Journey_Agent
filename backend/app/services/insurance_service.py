from datetime import datetime, timezone
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.insurance import Claim, ClaimDocument, PatientInsurance
from app.schemas.insurance import ClaimCreate


async def get_my_policies(db: AsyncSession, patient_id: str) -> List[PatientInsurance]:
    result = await db.execute(
        select(PatientInsurance).where(PatientInsurance.patient_id == patient_id)
    )
    return result.scalars().all()


async def submit_claim(db: AsyncSession, patient_id: str, data: ClaimCreate) -> Claim:
    claim = Claim(
        patient_id=patient_id,
        appointment_id=data.appointment_id,
        company_id=data.company_id,
        amount_claimed=data.amount_claimed,
        status="pending",
    )
    db.add(claim)
    await db.commit()
    await db.refresh(claim)
    return claim


async def list_claims_for_patient(db: AsyncSession, patient_id: str) -> List[Claim]:
    result = await db.execute(
        select(Claim)
        .where(Claim.patient_id == patient_id)
        .order_by(Claim.submitted_at.desc())
    )
    return result.scalars().all()


async def list_claims_for_company(db: AsyncSession, company_id: str) -> List[Claim]:
    result = await db.execute(
        select(Claim)
        .where(Claim.company_id == company_id)
        .order_by(Claim.submitted_at.desc())
    )
    return result.scalars().all()


async def get_claim_by_id(db: AsyncSession, claim_id: str) -> Claim:
    result = await db.execute(select(Claim).where(Claim.id == claim_id))
    claim = result.scalar_one_or_none()
    if not claim:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Claim not found")
    return claim


async def update_claim_status(
    db: AsyncSession,
    claim_id: str,
    new_status: str,
    amount_approved: Optional[float] = None,
) -> Claim:
    claim = await get_claim_by_id(db, claim_id)
    claim.status = new_status
    if amount_approved is not None:
        claim.amount_approved = amount_approved
    if new_status in ("approved", "rejected"):
        claim.resolved_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(claim)
    return claim


async def add_claim_document(
    db: AsyncSession,
    claim_id: str,
    file_path: str,
    file_type: Optional[str],
    ocr_text: Optional[str],
) -> ClaimDocument:
    doc = ClaimDocument(
        claim_id=claim_id,
        file_path=file_path,
        file_type=file_type,
        ocr_text=ocr_text,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    return doc
