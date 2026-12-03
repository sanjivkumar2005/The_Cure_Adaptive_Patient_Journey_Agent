from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import date, datetime


class ClaimCreate(BaseModel):
    appointment_id: Optional[str] = None
    company_id: str
    amount_claimed: float


class ClaimStatusUpdate(BaseModel):
    status: str
    amount_approved: Optional[float] = None


class ClaimOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    appointment_id: Optional[str] = None
    company_id: str
    amount_claimed: float
    amount_approved: Optional[float] = None
    status: str
    submitted_at: datetime
    resolved_at: Optional[datetime] = None


class PatientInsuranceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    company_id: str
    policy_number: str
    coverage_type: Optional[str] = None
    valid_from: Optional[date] = None
    valid_until: Optional[date] = None
    is_active: bool


class ClaimDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    claim_id: str
    file_path: str
    file_type: Optional[str] = None
    ocr_text: Optional[str] = None
    uploaded_at: datetime
