"""
Prescription Analysis Agent.

Two-node LangGraph: 'extract' calls the LLM with structured output,
'validate' checks each medication item for completeness.
"""

from __future__ import annotations

from typing import Annotated

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel
from typing_extensions import TypedDict

from app.agents.llm import get_llm

SYSTEM_PROMPT = (
    "You are a medical prescription parser. "
    "Extract all medication details from the OCR text of a prescription. "
    "Return structured data exactly matching the requested schema. "
    "If a field cannot be determined from the text, leave it as null."
)


# ---------------------------------------------------------------------------
# Output schemas
# ---------------------------------------------------------------------------

class MedicationItem(BaseModel):
    name: str
    dosage: str
    frequency: str
    duration: str | None = None
    instructions: str | None = None


class PrescriptionAnalysisOutput(BaseModel):
    medications: list[MedicationItem]
    doctor_name: str | None = None
    date: str | None = None
    diagnosis: str | None = None
    notes: str | None = None
    extraction_confidence: float = 1.0


# ---------------------------------------------------------------------------
# Internal state
# ---------------------------------------------------------------------------

class _PrescriptionState(TypedDict):
    messages: Annotated[list, add_messages]
    output: PrescriptionAnalysisOutput | None
    missing_fields: list[str]


# ---------------------------------------------------------------------------
# Graph nodes
# ---------------------------------------------------------------------------

def _build_graph() -> StateGraph:
    llm = get_llm()
    structured_llm = llm.with_structured_output(PrescriptionAnalysisOutput)

    def extract(state: _PrescriptionState) -> dict:
        result: PrescriptionAnalysisOutput = structured_llm.invoke(state["messages"])
        return {"output": result, "missing_fields": []}

    def validate(state: _PrescriptionState) -> dict:
        output = state["output"]
        if output is None:
            return {}

        missing: list[str] = []
        confidence = output.extraction_confidence

        for med in output.medications:
            for field_name in ("name", "dosage", "frequency"):
                value = getattr(med, field_name, None)
                if not value:
                    missing.append(field_name)
                    confidence = min(confidence, 0.5)

        output.extraction_confidence = confidence
        return {"output": output, "missing_fields": missing}

    graph = StateGraph(_PrescriptionState)
    graph.add_node("extract", extract)
    graph.add_node("validate", validate)
    graph.add_edge(START, "extract")
    graph.add_edge("extract", "validate")
    graph.add_edge("validate", END)
    return graph


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def run_prescription_analysis(ocr_text: str) -> PrescriptionAnalysisOutput:
    """Run the two-node prescription analysis graph and return the output."""
    graph = _build_graph()
    compiled = graph.compile()

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Prescription OCR text:\n\n{ocr_text}"),
    ]

    result = compiled.invoke(
        {"messages": messages, "output": None, "missing_fields": []}
    )
    return result["output"]
