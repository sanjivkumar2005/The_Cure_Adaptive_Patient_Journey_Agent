from pydantic import BaseModel, ConfigDict
from typing import Optional, Any
from datetime import datetime


class SymptomCreate(BaseModel):
    description: str
    severity: Optional[int] = None
    voice_input_used: bool = False
    language_used: Optional[str] = None


class SymptomOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    description: str
    severity: Optional[int] = None
    reported_at: datetime
    voice_input_used: bool
    language_used: Optional[str] = None
    analysis: Optional["SymptomAnalysisOut"] = None


class SymptomAnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    symptom_id: str
    agent_assessment: Optional[str] = None
    recommended_actions: Optional[Any] = None
    urgency_level: Optional[str] = None
    created_at: datetime
