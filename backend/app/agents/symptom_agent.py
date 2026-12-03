"""
Symptom Analysis Agent.

Uses a single-node LangGraph that calls the LLM with structured output to
perform medical triage.  Safety post-processing enforces 'seek emergency
care' for critical urgency levels.
"""

from __future__ import annotations

from typing import Annotated, Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel, field_validator
from typing_extensions import TypedDict

from app.agents.llm import get_llm

SYSTEM_PROMPT = (
    "You are a medical triage assistant. "
    "Analyse the described symptoms and patient history. "
    "Be conservative: when in doubt, recommend seeing a doctor. "
    "Never diagnose — only triage."
)

EMERGENCY_ACTION = "Seek emergency care immediately."


# ---------------------------------------------------------------------------
# Output schema
# ---------------------------------------------------------------------------

class SymptomAnalysisOutput(BaseModel):
    urgency_level: Literal["low", "medium", "high", "critical"]
    assessment: str
    recommended_actions: list[str]
    should_see_doctor: bool
    specialisation_needed: str | None = None

    @field_validator("assessment")
    @classmethod
    def _truncate_assessment(cls, v: str) -> str:
        return v[:300]

    @field_validator("recommended_actions")
    @classmethod
    def _cap_actions(cls, v: list[str]) -> list[str]:
        return v[:5]


# ---------------------------------------------------------------------------
# Internal state
# ---------------------------------------------------------------------------

class _SymptomState(TypedDict):
    messages: Annotated[list, add_messages]
    output: SymptomAnalysisOutput | None


# ---------------------------------------------------------------------------
# Graph node
# ---------------------------------------------------------------------------

def _build_graph() -> StateGraph:
    llm = get_llm()
    structured_llm = llm.with_structured_output(SymptomAnalysisOutput)

    def analyze(state: _SymptomState) -> dict:
        result: SymptomAnalysisOutput = structured_llm.invoke(state["messages"])

        # Safety post-processing
        if result.urgency_level == "critical":
            result.should_see_doctor = True
            actions = result.recommended_actions or []
            if EMERGENCY_ACTION not in actions:
                result.recommended_actions = [EMERGENCY_ACTION] + actions

        return {"output": result}

    graph = StateGraph(_SymptomState)
    graph.add_node("analyze", analyze)
    graph.add_edge(START, "analyze")
    graph.add_edge("analyze", END)
    return graph


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def run_symptom_analysis(
    symptom_text: str,
    patient_history: dict,
) -> SymptomAnalysisOutput:
    """Compile and run the graph; return structured triage output."""
    graph = _build_graph()
    compiled = graph.compile()

    history_summary = str(patient_history)[:800] if patient_history else "No prior history."

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(
            content=(
                f"Patient reported symptoms: {symptom_text}\n\n"
                f"Patient history summary: {history_summary}"
            )
        ),
    ]

    result = compiled.invoke({"messages": messages, "output": None})
    return result["output"]
