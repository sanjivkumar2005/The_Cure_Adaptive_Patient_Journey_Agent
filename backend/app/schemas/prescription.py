from pydantic import BaseModel, ConfigDict
from typing import Optional, Any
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
