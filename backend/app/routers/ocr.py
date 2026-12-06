from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status

from app.agents.prescription_agent import run_prescription_analysis
from app.config import settings
from app.dependencies import get_current_user
from app.ocr.processor import ocr_processor
from app.ocr.schemas import OCRResult
from app.schemas.prescription import (
    OCRResultOut,
    OCRWordOut,
    UncertainFieldOut,
)
from app.services.storage_service import upload_to_supabase_storage

router = APIRouter(prefix="/api/ocr", tags=["ocr"])


def _to_ocr_result_out(
    result: OCRResult,
    file_path: str | None = None,
    file_url: str | None = None,
    file_name: str | None = None,
    extracted_meds: list | None = None,
) -> OCRResultOut:
    return OCRResultOut(
        raw_text=result.raw_text,
        structured_data={
            "words": [w.model_dump() for w in result.words],
            "page_number": result.page_number,
            "medications": extracted_meds or [],
        },
        confidence_score=result.overall_confidence,
        uncertain_fields=[
            UncertainFieldOut(
                key=f.key, value=f.value, confidence=f.confidence
            )
            for f in result.uncertain_fields
        ],
        words=[OCRWordOut(text=w.text, confidence=w.confidence) for w in result.words],
        page_number=result.page_number,
        overall_confidence=result.overall_confidence,
        file_path=file_path,
        file_url=file_url,
        file_name=file_name,
    )


@router.post("/upload", response_model=OCRResultOut)
async def upload_document(
    file: UploadFile,
    current_user=Depends(get_current_user),
):
    file_bytes = await file.read()
    filename = file.filename or "upload"

    try:
        ocr_processor.validate_file(filename, file_bytes, settings.MAX_FILE_SIZE_MB)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    suffix = Path(filename).suffix.lower()
    stored = await upload_to_supabase_storage(
        bucket="prescriptions",
        file_bytes=file_bytes,
        filename=filename,
        content_type=file.content_type or "application/octet-stream",
        folder=str(current_user.id),
    )

    try:
        if suffix == ".pdf":
            pages = ocr_processor.extract_from_pdf(file_bytes)
            if not pages:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="PDF produced no pages",
                )
            res = pages[0]
        else:
            res = ocr_processor.extract_from_image(
                file_bytes, file.content_type or "image/png"
            )
        extracted = run_prescription_analysis(res.raw_text)
        meds = [m.model_dump() for m in extracted.medications]
        return _to_ocr_result_out(
            res,
            file_path=stored["storage_path"],
            file_url=stored["url"],
            file_name=filename,
            extracted_meds=meds,
        )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"OCR processing failed: {exc}",
        )
