"""
Symptom Analysis Agent.

Uses a single-node LangGraph calling the LLM with structured output for
medical triage. Enforces emergency guidance on critical symptoms and provides
a conservative safety fallback if the LLM service is unreachable.
"""

from __future__ import annotations

import logging
from typing import Annotated, Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, field_validator
from typing_extensions import TypedDict

from app.agents.llm import get_llm

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a medical triage assistant for THE CURE. "
    "Analyse the described symptoms (in English or Tamil) and patient history. "
    "Be conservative: when in doubt, recommend seeing a doctor. "
    "Never diagnose — only provide preliminary triage, urgency level, "
    "recommended medical specialty (one of: General Medicine, Cardiology, Neurology, "
    "Orthopedics, Dermatology, Pediatrics, ENT, Pulmonology, Ophthalmology, "
    "Gynecology, Endocrinology), and clear next steps. "
    "Never recommend home remedies as a replacement for professional medical care."
)

EMERGENCY_ACTION = "Seek emergency care immediately."
_EMERGENCY_KEYWORDS = (
    "chest pain", "chest tightness", "can't breathe", "cannot breathe", "breathless",
    "unconscious", "fainting", "seizure", "stroke", "severe bleeding", "paralysis",
    "நெஞ்சு வலி", "மூச்சு திணறல்", "மயக்கம்",
)


class SymptomAnalysisOutput(BaseModel):
    urgency_level: Literal["low", "medium", "high", "critical"]
    assessment: str
    recommended_actions: list[str]
    should_see_doctor: bool
    specialisation_needed: str | None = None
    emergency_warning: bool = False

    @field_validator("assessment")
    @classmethod
    def _truncate_assessment(cls, v: str) -> str:
        return v[:400]

    @field_validator("recommended_actions")
    @classmethod
    def _cap_actions(cls, v: list[str]) -> list[str]:
        return v[:5]


class _SymptomState(TypedDict):
    messages: Annotated[list, add_messages]
    output: SymptomAnalysisOutput | None


def _build_graph() -> StateGraph:
    llm = get_llm()
    structured_llm = llm.with_structured_output(SymptomAnalysisOutput)

    def analyze(state: _SymptomState) -> dict:
        result: SymptomAnalysisOutput = structured_llm.invoke(state["messages"])

        if result.urgency_level == "critical":
            result.should_see_doctor = True
            result.emergency_warning = True
            actions = result.recommended_actions or []
            if EMERGENCY_ACTION not in actions:
                result.recommended_actions = [EMERGENCY_ACTION] + actions

        return {"output": result}

    graph = StateGraph(_SymptomState)
    graph.add_node("analyze", analyze)
    graph.add_edge(START, "analyze")
    graph.add_edge("analyze", END)
    return graph


def _conservative_fallback(symptom_text: str, severity_score: int = 5) -> SymptomAnalysisOutput:
    text_lower = (symptom_text or "").lower()
    is_emerg = severity_score >= 9 or any(k in text_lower for k in _EMERGENCY_KEYWORDS)

    specialty = "General Medicine"
    if any(k in text_lower for k in ("chest", "heart", "palpitation", "நெஞ்சு")):
        specialty = "Cardiology"
    elif any(k in text_lower for k in ("breath", "cough", "wheez", "asthma", "மூச்சு", "இருமல்")):
        specialty = "Pulmonology"
    elif any(k in text_lower for k in ("headache", "dizzy", "numb", "seizure", "தலைவலி", "மயக்கம்")):
        specialty = "Neurology"
    elif any(k in text_lower for k in ("rash", "skin", "itch", "தோல்")):
        specialty = "Dermatology"
    elif any(k in text_lower for k in ("joint", "knee", "back pain", "fracture", "மூட்டு")):
        specialty = "Orthopedics"
    elif any(k in text_lower for k in ("eye", "vision", "கண்")):
        specialty = "Ophthalmology"
    elif any(k in text_lower for k in ("ear", "throat", "sinus", "தொண்டை", "காது")):
        specialty = "ENT"

    if is_emerg:
        return SymptomAnalysisOutput(
            urgency_level="critical",
            assessment=(
                "Your symptoms may indicate a medical emergency. This automated triage is not a diagnosis — "
                "please seek immediate emergency medical attention."
            ),
            recommended_actions=[
                EMERGENCY_ACTION,
                "Visit the nearest emergency department or call local emergency services.",
                f"Consult a {specialty} specialist urgently.",
            ],
            should_see_doctor=True,
            specialisation_needed=specialty,
            emergency_warning=True,
        )

    urg = "high" if severity_score >= 7 else ("medium" if severity_score >= 4 else "low")
    return SymptomAnalysisOutput(
        urgency_level=urg,
        assessment=(
            f"Preliminary triage (not a medical diagnosis): Your symptoms warrant evaluation by a {specialty} clinician. "
            "Monitor for worsening signs and seek urgent care if red-flag symptoms appear."
        ),
        recommended_actions=[
            f"Schedule an appointment with a {specialty} doctor.",
            "Keep track of symptom progression, temperature, and duration.",
            "Seek emergency care immediately if breathing difficulty or chest pain develops.",
        ],
        should_see_doctor=True,
        specialisation_needed=specialty,
        emergency_warning=False,
    )


def run_symptom_analysis(
    symptom_text: str,
    patient_history: dict,
    severity_score: int = 5,
) -> SymptomAnalysisOutput:
    """Compile and run the graph; fall back safely if LLM is unavailable."""
    try:
        graph = _build_graph()
        compiled = graph.compile()
        history_summary = str(patient_history)[:800] if patient_history else "No prior history."
        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(
                content=(
                    f"Patient reported symptoms: {symptom_text}\n"
                    f"Reported severity score (1-10): {severity_score}\n"
                    f"Patient history summary: {history_summary}"
                )
            ),
        ]
        result = compiled.invoke({"messages": messages, "output": None})
        out = result["output"]
        if any(k in (symptom_text or "").lower() for k in _EMERGENCY_KEYWORDS) or severity_score >= 9:
            out.urgency_level = "critical"
            out.emergency_warning = True
            out.should_see_doctor = True
            if EMERGENCY_ACTION not in out.recommended_actions:
                out.recommended_actions = [EMERGENCY_ACTION] + out.recommended_actions[:4]
        return out
    except Exception as exc:
        logger.warning("LLM symptom analysis unavailable (%s); using conservative fallback", exc)
        return _conservative_fallback(symptom_text, severity_score)
