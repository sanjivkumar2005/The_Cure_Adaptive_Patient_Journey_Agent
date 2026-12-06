from datetime import date, datetime
from typing import Any, List, Optional
from pydantic import BaseModel, ConfigDict, field_validator, model_validator


class ClaimCreate(BaseModel):
    appointment_id: Optional[str] = None
    prescription_id: Optional[str] = None
    patient_id: Optional[str] = None
    hospital_id: Optional[str] = None
    policy_id: Optional[str] = None
    company_id: Optional[str] = None
    amount_claimed: float
    treatment_details: Optional[str] = None


class ClaimStatusUpdate(BaseModel):
    status: str
    amount_approved: Optional[float] = None
    rejection_reason: Optional[str] = None
    review_comments: Optional[str] = None


class ClaimPredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    claim_id: str
    predicted_outcome: str
    is_eligible: bool
    confidence: Optional[float] = None
    risk_level: str
    risk_indicators: List[str] = []
    contributing_factors: List[Any] = []
    recommended_amount: Optional[float] = None
    model_name: Optional[str] = None
    created_at: datetime

    @field_validator("id", "claim_id", mode="before")
    @classmethod
    def _uuid_to_str(cls, v):
        return str(v) if v is not None else v


class ClaimAuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    claim_id: str
    actor_id: Optional[str] = None
    actor_role: Optional[str] = None
    action: str
    previous_status: Optional[str] = None
    new_status: Optional[str] = None
    comments: Optional[str] = None
    created_at: datetime

    @field_validator("id", "claim_id", "actor_id", mode="before")
    @classmethod
    def _uuid_to_str(cls, v):
        return str(v) if v is not None else v


class ClaimOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    hospital_id: Optional[str] = None
    appointment_id: Optional[str] = None
    prescription_id: Optional[str] = None
    policy_id: Optional[str] = None
    company_id: str
    claim_number: Optional[str] = None
    amount_claimed: float
    amount_approved: Optional[float] = None
    treatment_details: Optional[str] = None
    predicted_status: Optional[str] = None
    approval_probability: Optional[float] = None
    status: str
    rejection_reason: Optional[str] = None
    review_comments: Optional[str] = None
    submitted_at: datetime
    resolved_at: Optional[datetime] = None
    # Enriched display fields
    patient_name: Optional[str] = None
    patient_number: Optional[str] = None
    hospital_name: Optional[str] = None
    company_name: Optional[str] = None
    policy_number: Optional[str] = None
    latest_prediction: Optional[ClaimPredictionOut] = None

    @field_validator("id", "patient_id", "hospital_id", "appointment_id", "prescription_id", "policy_id", "company_id", mode="before")
    @classmethod
    def _uuid_to_str(cls, v):
        return str(v) if v is not None else v


class PatientInsuranceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    company_id: str
    policy_number: str
    coverage_type: Optional[str] = None
    coverage_amount: Optional[float] = None
    premium_amount: Optional[float] = None
    deductible_amount: Optional[float] = None
    valid_from: Optional[date] = None
    valid_until: Optional[date] = None
    is_active: bool
    patient_name: Optional[str] = None
    patient_number: Optional[str] = None
    company_name: Optional[str] = None

    @field_validator("id", "patient_id", "company_id", mode="before")
    @classmethod
    def _uuid_to_str(cls, v):
        return str(v) if v is not None else v


class ClaimDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    claim_id: str
    file_path: str
    file_name: Optional[str] = None
    file_type: Optional[str] = None
    file_url: Optional[str] = None
    ocr_text: Optional[str] = None
    ocr_confidence: Optional[float] = None
    uploaded_at: datetime

    @field_validator("id", "claim_id", mode="before")
    @classmethod
    def _uuid_to_str(cls, v):
        return str(v) if v is not None else v

    @model_validator(mode="after")
    def set_file_name(self) -> "ClaimDocumentOut":
        if not self.file_name and self.file_path:
            from pathlib import Path
            self.file_name = Path(self.file_path).name
        return self
