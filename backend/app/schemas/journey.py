from pydantic import BaseModel, ConfigDict
from typing import Optional, Any
from datetime import datetime


class JourneyPhaseUpdate(BaseModel):
    phase: str


class JourneyStateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    patient_id: str
    current_phase: str
    agent_context: Optional[Any] = None
    last_updated: datetime
