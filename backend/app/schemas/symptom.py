from datetime import datetime
from typing import Any, List, Optional, Union
from pydantic import BaseModel, ConfigDict, field_validator


class SymptomCreate(BaseModel):
    description: str
    severity: Optional[Union[int, str]] = None
    duration: Optional[str] = None
    selected_symptoms: Optional[List[str]] = None
    voice_input_used: bool = False
    language_used: Optional[str] = "en"


class SymptomAnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    symptom_id: str
    agent_assessment: Optional[str] = None
    recommended_actions: Optional[Any] = None
    urgency_level: Optional[str] = None
    recommended_specialty: Optional[str] = None
    emergency_warning: bool = False
    created_at: datetime

    @field_validator("id", "symptom_id", mode="before")
    @classmethod
    def _uuid_to_str(cls, v):
        return str(v) if v is not None else v


class SymptomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    description: str
    severity: Optional[Union[int, str]] = None
    severity_score: Optional[int] = None
    duration: Optional[str] = None
    selected_symptoms: List[str] = []
    reported_at: datetime
    voice_input_used: bool
    language_used: Optional[str] = None
    analysis: Optional[SymptomAnalysisOut] = None
    recommended_doctors: List[Any] = []
    recommended_hospitals: List[Any] = []

    @field_validator("id", "patient_id", mode="before")
    @classmethod
    def _uuid_to_str(cls, v):
        return str(v) if v is not None else v
