from pydantic import BaseModel, ConfigDict
from typing import Optional, Any, List
from datetime import datetime


class PrescriptionCreate(BaseModel):
    appointment_id: Optional[str] = None
    patient_id: str
    raw_ocr_text: Optional[str] = None
    structured_data: Optional[Any] = None
    confidence_score: Optional[float] = None


class PrescriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    appointment_id: Optional[str] = None
    doctor_id: str
    patient_id: str
    raw_ocr_text: Optional[str] = None
    structured_data: Optional[Any] = None
    confidence_score: Optional[float] = None
    is_verified: bool
    verified_at: Optional[datetime] = None
    created_at: datetime


class OCRWordOut(BaseModel):
    text: str
    confidence: float


class UncertainFieldOut(BaseModel):
    key: str
    value: str
    confidence: float


class OCRResultOut(BaseModel):
    """Prescription-domain OCR result schema (plan.md item 12).

    The plan-required fields are raw_text, structured_data,
    confidence_score and uncertain_fields; the remaining fields mirror
    app.ocr.schemas.OCRResult so the OCR router can serve this model
    directly without losing information.
    """
    raw_text: str
    structured_data: Optional[Any] = None
    confidence_score: float
    uncertain_fields: List[UncertainFieldOut]
    words: List[OCRWordOut] = []
    page_number: int = 1
    overall_confidence: Optional[float] = None
