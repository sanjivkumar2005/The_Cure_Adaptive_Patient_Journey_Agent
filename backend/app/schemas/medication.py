from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import date, datetime


class MedicationScheduleCreate(BaseModel):
    prescription_id: Optional[str] = None
    medication_name: str
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None


class MedicationScheduleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    prescription_id: Optional[str] = None
    patient_id: str
    medication_name: str
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_active: bool
    created_at: datetime


class AdherenceCreate(BaseModel):
    schedule_id: str
    was_taken: bool
    taken_at: Optional[datetime] = None
    notes: Optional[str] = None


class AdherenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    schedule_id: str
    taken_at: Optional[datetime] = None
    was_taken: bool
    notes: Optional[str] = None
