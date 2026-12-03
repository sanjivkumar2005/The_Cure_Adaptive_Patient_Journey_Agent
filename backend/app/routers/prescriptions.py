from typing import List, Optional

from fastapi import APIRouter, Depends, Form
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.prescription import PrescriptionCreate, PrescriptionOut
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
    data = PrescriptionCreate(
        appointment_id=appointment_id,
        patient_id=patient_id,
        raw_ocr_text=ocr_text,
        structured_data={"corrected_fields": corrected_fields} if corrected_fields else None,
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


@router.put("/{prescription_id}/verify", response_model=PrescriptionOut)
async def verify_prescription(
    prescription_id: str,
    current_user=Depends(require_role("doctor")),
    db: AsyncSession = Depends(get_db),
):
    return await prescription_service.verify_prescription(db, prescription_id)
