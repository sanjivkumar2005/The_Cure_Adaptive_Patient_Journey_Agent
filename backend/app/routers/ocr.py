import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status

from app.config import settings
from app.dependencies import get_current_user
from app.ocr.processor import ocr_processor
from app.ocr.schemas import OCRResult

router = APIRouter(prefix="/api/ocr", tags=["ocr"])


@router.post("/upload", response_model=OCRResult)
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
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / f"{uuid.uuid4()}{suffix}"
    dest.write_bytes(file_bytes)

    try:
        if suffix == ".pdf":
            pages = ocr_processor.extract_from_pdf(file_bytes)
            if not pages:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="PDF produced no pages",
                )
            # Return first page result; caller can iterate if needed
            return pages[0]
        else:
            return ocr_processor.extract_from_image(file_bytes, file.content_type or "image/png")
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"OCR processing failed: {exc}",
        )
