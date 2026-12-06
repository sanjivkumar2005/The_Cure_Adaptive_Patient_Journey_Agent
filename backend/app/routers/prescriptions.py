import json
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile
from fastapi import status as http_status
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.prescription_agent import run_prescription_analysis
from app.config import settings
from app.database import get_db
from app.dependencies import resolve_hospital_context
from app.ocr.processor import ocr_processor
from app.schemas.prescription import (
    OCRResultOut,
    PrescriptionCreate,
    PrescriptionMedicineIn,
    PrescriptionOut,
    UncertainFieldOut,
)
from app.security.rbac import require_role
from app.services import patient_service, prescription_service
from app.services.storage_service import upload_to_supabase_storage

router = APIRouter(prefix="/api/prescriptions", tags=["prescriptions"])


async def _require_prescription_access(db, current_user, rx):
    if current_user.role == "patient":
        if str(rx.patient_id) != str(current_user.id):
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Cannot access another patient's prescription",
            )
        return

    ctx = await resolve_hospital_context(db, current_user)
    if ctx is None:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="No hospital linkage for this account",
        )

    if current_user.role == "doctor" and str(rx.doctor_id) == str(current_user.id):
        return

    if rx.hospital_id and str(rx.hospital_id) == str(ctx.hospital_id):
        return

    has_rel = await patient_service.has_care_relationship(
        db, rx.patient_id, ctx.hospital_id
    )
    if not has_rel:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="No care relationship with this patient at your hospital",
        )


@router.post("/upload-extract")
async def upload_and_extract_prescription(
    file: UploadFile,
    current_user=Depends(require_role("patient", "doctor", "hospital_staff")),
):
    """Upload a prescription image/PDF to Storage, run OCR + AI medicine extraction."""
    file_bytes = await file.read()
    filename = file.filename or "prescription.png"
    try:
        ocr_processor.validate_file(filename, file_bytes, settings.MAX_FILE_SIZE_MB)
    except ValueError as exc:
        raise HTTPException(status_code=http_status.HTTP_400_BAD_REQUEST, detail=str(exc))

    stored = await upload_to_supabase_storage(
        bucket="prescriptions",
        file_bytes=file_bytes,
        filename=filename,
        content_type=file.content_type or "application/octet-stream",
        folder=str(current_user.id),
    )

    try:
        if filename.lower().endswith(".pdf"):
            pages = ocr_processor.extract_from_pdf(file_bytes)
            raw_text = "\n".join(p.raw_text for p in pages)
            confidence = pages[0].overall_confidence if pages else 0.0
            uncertain = pages[0].uncertain_fields if pages else []
        else:
            res = ocr_processor.extract_from_image(file_bytes, file.content_type or "image/png")
            raw_text = res.raw_text
            confidence = res.overall_confidence
            uncertain = res.uncertain_fields
    except Exception as exc:
        raise HTTPException(
            status_code=http_status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Prescription extraction failed: {exc}. You can still enter medicines manually.",
        )

    if not raw_text.strip():
        raise HTTPException(
            status_code=http_status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No readable text detected in the uploaded image. Please upload a clearer photo or enter medicines manually.",
        )

    extracted = run_prescription_analysis(raw_text)
    return {
        "file_path": stored["storage_path"],
        "file_url": stored["url"],
        "file_name": filename,
        "raw_ocr_text": raw_text,
        "confidence_score": confidence,
        "uncertain_fields": [u.model_dump() for u in uncertain],
        "doctor_name": extracted.doctor_name,
        "date": extracted.date,
        "diagnosis": extracted.diagnosis,
        "notes": extracted.notes,
        "medicines": [
            {
                "medicine_name": m.name,
                "dosage": m.dosage,
                "frequency": m.frequency,
                "duration": m.duration,
                "instructions": m.instructions,
            }
            for m in extracted.medications
        ],
    }


@router.post("", response_model=PrescriptionOut, status_code=201)
async def create_prescription(
    request: Request,
    current_user=Depends(require_role("patient", "doctor", "hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    """Accepts either JSON PrescriptionCreate or multipart Form fields."""
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        body = await request.json()
        data = PrescriptionCreate.model_validate(body)
    else:
        form = await request.form()
        patient_id = form.get("patient_id")
        ocr_text = form.get("ocr_text") or form.get("raw_ocr_text")
        corrected_fields = form.get("corrected_fields")
        appointment_id = form.get("appointment_id")
        diagnosis = form.get("diagnosis")
        notes = form.get("notes")
        medicines_raw = form.get("medicines")

        structured = None
        if corrected_fields:
            try:
                parsed = json.loads(str(corrected_fields))
                structured = parsed if isinstance(parsed, dict) else {"corrected_fields": parsed}
            except json.JSONDecodeError:
                structured = {"corrected_fields": str(corrected_fields)}

        meds_list = None
        if medicines_raw:
            try:
                meds_parsed = json.loads(str(medicines_raw))
                if isinstance(meds_parsed, list):
                    meds_list = [PrescriptionMedicineIn.model_validate(m) for m in meds_parsed]
            except Exception:
                pass

        data = PrescriptionCreate(
            appointment_id=str(appointment_id) if appointment_id else None,
            patient_id=str(patient_id) if patient_id else None,
            raw_ocr_text=str(ocr_text) if ocr_text else None,
            structured_data=structured,
            diagnosis=str(diagnosis) if diagnosis else None,
            notes=str(notes) if notes else None,
            medicines=meds_list,
        )

    if current_user.role == "patient":
        data.patient_id = str(current_user.id)
        return await prescription_service.create_prescription(
            db,
            actor_user_id=current_user.id,
            data=data,
            doctor_user_id=None,
            hospital_id=data.hospital_id,
            is_verified=False,
        )

    ctx = await resolve_hospital_context(db, current_user)
    if ctx is None:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="No hospital linkage for this account",
        )
    if not data.patient_id:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail="patient_id is required",
        )
    has_rel = await patient_service.has_care_relationship(db, data.patient_id, ctx.hospital_id)
    if not has_rel:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="No care relationship with this patient at your hospital",
        )

    return await prescription_service.create_prescription(
        db,
        actor_user_id=current_user.id,
        data=data,
        doctor_user_id=current_user.id if current_user.role == "doctor" else None,
        hospital_id=ctx.hospital_id,
        is_verified=(current_user.role == "doctor"),
    )


@router.get("/my", response_model=List[PrescriptionOut])
async def get_my_prescriptions(
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    return await prescription_service.list_by_patient(db, current_user.id)


@router.get("/hospital", response_model=List[PrescriptionOut])
async def get_hospital_prescriptions(
    current_user=Depends(require_role("hospital_staff", "doctor")),
    db: AsyncSession = Depends(get_db),
):
    ctx = await resolve_hospital_context(db, current_user)
    if ctx is None:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="No hospital linkage for this account",
        )
    return await prescription_service.list_by_hospital(db, ctx.hospital_id)


@router.get("/patient/{patient_id}", response_model=List[PrescriptionOut])
async def get_by_patient(
    patient_id: str,
    current_user=Depends(require_role("doctor", "hospital_staff", "patient")),
    db: AsyncSession = Depends(get_db),
):
    if current_user.role == "patient":
        if str(patient_id) != str(current_user.id):
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Cannot access another patient's prescriptions",
            )
        return await prescription_service.list_by_patient(db, patient_id)

    ctx = await resolve_hospital_context(db, current_user)
    if ctx is None:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="No hospital linkage for this account",
        )
    has_rel = await patient_service.has_care_relationship(db, patient_id, ctx.hospital_id)
    if not has_rel:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN,
            detail="No care relationship with this patient at your hospital",
        )
    return await prescription_service.list_by_patient(db, patient_id)


@router.get("/{prescription_id}", response_model=PrescriptionOut)
async def get_prescription(
    prescription_id: str,
    current_user=Depends(require_role("doctor", "hospital_staff", "patient")),
    db: AsyncSession = Depends(get_db),
):
    rx = await prescription_service.get_raw_by_id(db, prescription_id)
    await _require_prescription_access(db, current_user, rx)
    return await prescription_service.get_by_id(db, prescription_id)


@router.get("/{prescription_id}/ocr", response_model=OCRResultOut)
async def get_prescription_ocr(
    prescription_id: str,
    current_user=Depends(require_role("doctor", "hospital_staff", "patient")),
    db: AsyncSession = Depends(get_db),
):
    rx = await prescription_service.get_raw_by_id(db, prescription_id)
    await _require_prescription_access(db, current_user, rx)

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
        confidence_score=float(rx.confidence_score) if rx.confidence_score is not None else 0.0,
        uncertain_fields=uncertain_fields,
        file_path=rx.file_path,
        file_url=rx.file_url,
        file_name=rx.file_name,
    )


@router.put("/{prescription_id}/verify", response_model=PrescriptionOut)
async def verify_prescription(
    prescription_id: str,
    current_user=Depends(require_role("doctor", "hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    rx = await prescription_service.get_raw_by_id(db, prescription_id)
    await _require_prescription_access(db, current_user, rx)
    return await prescription_service.verify_prescription(db, prescription_id, verifier_id=current_user.id)
