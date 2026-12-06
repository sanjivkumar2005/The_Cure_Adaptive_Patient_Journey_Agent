"""
Prescription Analysis Agent.

Two-node LangGraph: 'extract' calls the LLM with structured output,
'validate' checks each medication item for completeness.
Includes deterministic regex parser fallback if the LLM is unavailable.
"""

from __future__ import annotations

import logging
import re
from typing import Annotated

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from pydantic import BaseModel
from typing_extensions import TypedDict

from app.agents.llm import get_llm

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "You are a medical prescription parser. "
    "Extract all medication details from the OCR text of a prescription. "
    "Return structured data exactly matching the requested schema. "
    "If a field cannot be determined from the text, leave it as null."
)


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


class _PrescriptionState(TypedDict):
    messages: Annotated[list, add_messages]
    output: PrescriptionAnalysisOutput | None
    missing_fields: list[str]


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


def _regex_fallback(ocr_text: str) -> PrescriptionAnalysisOutput:
    meds: list[MedicationItem] = []
    doc_match = re.search(r"(Dr\.?\s+[A-Za-z.\s]{2,40})", ocr_text or "")
    date_match = re.search(r"(\d{4}-\d{2}-\d{2}|\d{2}[/-]\d{2}[/-]\d{4})", ocr_text or "")

    # Match lines like "Paracetamol 500mg twice daily for 5 days"
    pattern = re.compile(
        r"([A-Z][A-Za-z0-9\-]+(?:\s+[A-Z0-9][A-Za-z0-9\-]+)?)\s+(\d+\s*(?:mg|ml|mcg|iu|g))\b([^;\n]*)",
        re.IGNORECASE,
    )
    for m in pattern.finditer(ocr_text or ""):
        name = m.group(1).strip()
        dosage = m.group(2).strip()
        tail = m.group(3).strip()
        freq = "once daily"
        if any(k in tail.lower() for k in ("twice", "1-0-1", "bd")):
            freq = "twice daily"
        elif any(k in tail.lower() for k in ("three", "thrice", "1-1-1", "tds")):
            freq = "three times daily"
        dur_m = re.search(r"(\d+\s*(?:days?|weeks?|months?))", tail, re.IGNORECASE)
        meds.append(
            MedicationItem(
                name=name,
                dosage=dosage,
                frequency=freq,
                duration=dur_m.group(1) if dur_m else None,
                instructions=tail or None,
            )
        )

    return PrescriptionAnalysisOutput(
        medications=meds,
        doctor_name=doc_match.group(1).strip() if doc_match else None,
        date=date_match.group(1) if date_match else None,
        extraction_confidence=0.65 if meds else 0.25,
    )


def run_prescription_analysis(ocr_text: str) -> PrescriptionAnalysisOutput:
    """Run the two-node prescription analysis graph with deterministic fallback."""
    if not (ocr_text or "").strip():
        return PrescriptionAnalysisOutput(medications=[], extraction_confidence=0.0)

    try:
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
    except Exception as exc:
        logger.warning("LLM prescription analysis unavailable (%s); using regex fallback", exc)
        return _regex_fallback(ocr_text)
