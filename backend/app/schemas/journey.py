from datetime import datetime
from typing import Any, List, Optional
from pydantic import BaseModel, ConfigDict, field_validator


class JourneyPhaseUpdate(BaseModel):
    phase: str


class JourneyStateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    current_phase: str
    completed_phases: List[str] = []
    digital_twin_data: Optional[Any] = None
    agent_context: Optional[Any] = None
    last_updated: datetime

    @field_validator("id", "patient_id", mode="before")
    @classmethod
    def _uuid_to_str(cls, v):
        return str(v) if v is not None else v
