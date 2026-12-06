from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, field_validator


class MedicationScheduleCreate(BaseModel):
    prescription_id: Optional[str] = None
    medication_name: str
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    scheduled_times: Optional[List[str]] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    instructions: Optional[str] = None
    morning: bool = False
    afternoon: bool = False
    night: bool = False


class MedicationScheduleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    prescription_id: Optional[str] = None
    patient_id: str
    medication_name: str
    dosage: Optional[str] = None
    frequency: Optional[str] = None
    scheduled_times: List[str] = []
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    instructions: Optional[str] = None
    morning: bool = False
    afternoon: bool = False
    night: bool = False
    is_active: bool
    created_at: datetime

    @field_validator("id", "prescription_id", "patient_id", mode="before")
    @classmethod
    def _uuid_to_str(cls, v):
        return str(v) if v is not None else v


class AdherenceCreate(BaseModel):
    schedule_id: str
    was_taken: bool
    taken_at: Optional[datetime] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class AdherenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    schedule_id: str
    patient_id: Optional[str] = None
    scheduled_time: Optional[datetime] = None
    taken_at: Optional[datetime] = None
    was_taken: bool
    status: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("id", "schedule_id", "patient_id", mode="before")
    @classmethod
    def _uuid_to_str(cls, v):
        return str(v) if v is not None else v


class SideEffectQuestion(BaseModel):
    medication_name: str
    question: str
    language: str = "en"


class SideEffectAnswer(BaseModel):
    medication_name: str
    answer: str
    disclaimer: str
    seek_emergency_if: List[str] = []
