from pydantic import BaseModel, ConfigDict, model_validator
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
    # Enriched display fields (populated by service layer when available)
    patient_name: Optional[str] = None
    policy_number: Optional[str] = None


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
    file_name: Optional[str] = None
    file_type: Optional[str] = None
    ocr_text: Optional[str] = None
    uploaded_at: datetime

    @model_validator(mode="after")
    def set_file_name(self) -> "ClaimDocumentOut":
        if not self.file_name and self.file_path:
            from pathlib import Path
            self.file_name = Path(self.file_path).name
        return self
