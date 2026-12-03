import json
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, Form
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.prescription import (
    OCRResultOut,
    PrescriptionCreate,
    PrescriptionOut,
    UncertainFieldOut,
)
from app.security.rbac import require_role
from app.services import prescription_service

router = APIRouter(prefix="/api/prescriptions", tags=["prescriptions"])


@router.post("", response_model=PrescriptionOut, status_code=201)
async def create_prescription(
    patient_id: str = Form(...),
    ocr_text: Optional[str] = Form(None),
    corrected_fields: Optional[str] = Form(None),
    appointment_id: Optional[str] = Form(None),
    current_user=Depends(require_role("doctor", "hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    structured = None
    if corrected_fields:
        try:
            parsed = json.loads(corrected_fields)
            structured = parsed if isinstance(parsed, dict) else {"corrected_fields": parsed}
        except json.JSONDecodeError:
            structured = {"corrected_fields": corrected_fields}
    data = PrescriptionCreate(
        appointment_id=appointment_id,
        patient_id=patient_id,
        raw_ocr_text=ocr_text,
        structured_data=structured,
        confidence_score=None,
    )
    return await prescription_service.create_prescription(db, current_user.id, data)


@router.get("/patient/{patient_id}", response_model=List[PrescriptionOut])
async def get_by_patient(
    patient_id: str,
    current_user=Depends(require_role("doctor", "hospital_staff", "patient")),
    db: AsyncSession = Depends(get_db),
):
    return await prescription_service.list_by_patient(db, patient_id)


@router.get("/{prescription_id}", response_model=PrescriptionOut)
async def get_prescription(
    prescription_id: str,
    current_user=Depends(require_role("doctor", "hospital_staff", "patient")),
    db: AsyncSession = Depends(get_db),
):
    return await prescription_service.get_by_id(db, prescription_id)


@router.get("/{prescription_id}/ocr", response_model=OCRResultOut)
async def get_prescription_ocr(
    prescription_id: str,
    current_user=Depends(require_role("doctor", "hospital_staff", "patient")),
    db: AsyncSession = Depends(get_db),
):
    """Return the stored OCR data for a prescription as OCRResultOut."""
    rx = await prescription_service.get_by_id(db, prescription_id)

    uncertain_fields: List[UncertainFieldOut] = []
    structured: Optional[Any] = rx.structured_data
    if isinstance(structured, dict):
        for item in structured.get("uncertain_fields", []) or []:
            if isinstance(item, dict):
                uncertain_fields.append(
                    UncertainFieldOut(
                        key=str(item.get("key", "")),
                        value=str(item.get("value", "")),
                        confidence=float(item.get("confidence", 0.0)),
                    )
                )

    return OCRResultOut(
        raw_text=rx.raw_ocr_text or "",
        structured_data=rx.structured_data,
        confidence_score=rx.confidence_score or 0.0,
        uncertain_fields=uncertain_fields,
    )


@router.put("/{prescription_id}/verify", response_model=PrescriptionOut)
async def verify_prescription(
    prescription_id: str,
    current_user=Depends(require_role("doctor")),
    db: AsyncSession = Depends(get_db),
):
    return await prescription_service.verify_prescription(db, prescription_id)
