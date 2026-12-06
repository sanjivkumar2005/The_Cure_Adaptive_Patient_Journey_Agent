from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, field_validator


class AppointmentCreate(BaseModel):
    doctor_id: Optional[str] = None
    hospital_id: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    reason: Optional[str] = None
    appointment_type: Optional[str] = "in_person"


class AppointmentStatusUpdate(BaseModel):
    status: str
    notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    consultation_summary: Optional[str] = None


class AppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    doctor_id: Optional[str] = None
    hospital_id: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    status: str
    reason: Optional[str] = None
    notes: Optional[str] = None
    rejection_reason: Optional[str] = None
    consultation_summary: Optional[str] = None
    appointment_type: Optional[str] = "in_person"
    created_at: datetime
    # Enriched display fields
    patient_name: Optional[str] = None
    patient_number: Optional[str] = None
    doctor_name: Optional[str] = None
    doctor_specialisation: Optional[str] = None
    hospital_name: Optional[str] = None

    @field_validator("id", "patient_id", "doctor_id", "hospital_id", mode="before")
    @classmethod
    def _uuid_to_str(cls, v):
        return str(v) if v is not None else v
