from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime


class AppointmentCreate(BaseModel):
    doctor_id: Optional[str] = None
    hospital_id: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    reason: Optional[str] = None


class AppointmentStatusUpdate(BaseModel):
    status: str
    notes: Optional[str] = None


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
    created_at: datetime
    # Enriched display fields
    patient_name: Optional[str] = None
    doctor_name: Optional[str] = None
    hospital_name: Optional[str] = None
