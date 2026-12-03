"""
PatientJourneyState – shared TypedDict for the LangGraph agents.
"""

from __future__ import annotations

from typing import Annotated, Any

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class PatientJourneyState(TypedDict):
    patient_id: str
    current_phase: str
    symptoms: list[dict]
    symptom_analysis: dict | None
    appointments: list[dict]
    prescriptions: list[dict]
    medications: list[dict]
    claims: list[dict]
    messages: Annotated[list[BaseMessage], add_messages]
    next_action: str | None
    error: str | None
