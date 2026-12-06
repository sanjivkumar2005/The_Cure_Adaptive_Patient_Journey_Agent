from datetime import date, datetime
from typing import Any, List, Optional
from pydantic import BaseModel, ConfigDict, field_validator


class PrescriptionMedicineIn(BaseModel):
    medicine_name: str
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    duration: Optional[str] = None
    instructions: Optional[str] = None


class PrescriptionCreate(BaseModel):
    appointment_id: Optional[str] = None
    hospital_id: Optional[str] = None
    patient_id: Optional[str] = None
    doctor_name: Optional[str] = None
    prescription_date: Optional[date] = None
    diagnosis: Optional[str] = None
    notes: Optional[str] = None
    raw_ocr_text: Optional[str] = None
    structured_data: Optional[Any] = None
    confidence_score: Optional[float] = None
    file_path: Optional[str] = None
    file_url: Optional[str] = None
    file_name: Optional[str] = None
    medicines: Optional[List[PrescriptionMedicineIn]] = None
    auto_create_schedule: bool = True


class PrescriptionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    appointment_id: Optional[str] = None
    doctor_id: Optional[str] = None
    hospital_id: Optional[str] = None
    patient_id: str
    patient_name: Optional[str] = None
    doctor_name: Optional[str] = None
    hospital_name: Optional[str] = None
    prescription_date: Optional[date] = None
    diagnosis: Optional[str] = None
    notes: Optional[str] = None
    raw_ocr_text: Optional[str] = None
    structured_data: Optional[Any] = None
    confidence_score: Optional[float] = None
    is_verified: bool
    verified_at: Optional[datetime] = None
    file_path: Optional[str] = None
    file_url: Optional[str] = None
    file_name: Optional[str] = None
    medicines: List[PrescriptionMedicineIn] = []
    created_at: datetime

    @field_validator("id", "appointment_id", "doctor_id", "hospital_id", "patient_id", mode="before")
    @classmethod
    def _uuid_to_str(cls, v):
        return str(v) if v is not None else v


class OCRWordOut(BaseModel):
    text: str
    confidence: float


class UncertainFieldOut(BaseModel):
    key: str
    value: str
    confidence: float


class OCRResultOut(BaseModel):
    raw_text: str
    structured_data: Optional[Any] = None
    confidence_score: float
    uncertain_fields: List[UncertainFieldOut]
    words: List[OCRWordOut] = []
    page_number: int = 1
    overall_confidence: Optional[float] = None
    file_path: Optional[str] = None
    file_url: Optional[str] = None
    file_name: Optional[str] = None
