"""
Journey Orchestrator – central LangGraph agent that coordinates all
specialised sub-agents for a patient's healthcare journey.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

from langgraph.graph import END, START, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.state import PatientJourneyState
from app.services import journey_service, notification_service
from app.services import (
    appointment_service,
    insurance_service,
    medication_service,
    prescription_service,
    symptom_service,
)
from app.services import patient_service

logger = logging.getLogger(__name__)


def _safe_list(obj: Any) -> list[dict]:
    """Convert a list of ORM objects or dicts to a plain list of dicts."""
    if obj is None:
        return []
    out = []
    for item in obj:
        if isinstance(item, dict):
            out.append(item)
        elif hasattr(item, "__dict__"):
            out.append({k: v for k, v in vars(item).items() if not k.startswith("_")})
        else:
            out.append({"value": str(item)})
    return out


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Orchestrator class
# ---------------------------------------------------------------------------

class JourneyOrchestrator:
    """
    Wraps a LangGraph StateGraph that routes a patient through their
    healthcare journey phases.

    Nodes
    -----
    route                   – reads current_phase, sets next_action
    symptom_analysis        – calls run_symptom_analysis
    appointment_coordination– checks appointment list
    prescription_processing – calls run_prescription_analysis on unverified prescriptions
    medication_monitoring   – calls run_medication_reminders
    insurance_coordination  – calls run_claim_assessment on pending claims
    journey_complete        – marks journey as completed

    Edges
    -----
    START → route
    route → (conditional) → specialist node or journey_complete
    each specialist node → route
    journey_complete → END
    """

    # Phase → agent node mapping
    _PHASE_TO_NODE: dict[str, str] = {
        "intake": "symptom_analysis",
        "symptom_analysis": "symptom_analysis",
        "appointment": "appointment_coordination",
        "prescription": "prescription_processing",
        "medication": "medication_monitoring",
        "insurance": "insurance_coordination",
        "completed": "journey_complete",
    }

    _PHASE_ORDER = [
        "symptom_analysis",
        "appointment_coordination",
        "prescription_processing",
        "medication_monitoring",
        "insurance_coordination",
        "journey_complete",
    ]

    def __init__(self) -> None:
        self._db: AsyncSession | None = None

    # ------------------------------------------------------------------
    # Node implementations
    # ------------------------------------------------------------------

    async def _node_route(self, state: PatientJourneyState) -> dict:
        phase = state.get("current_phase", "intake")
        next_node = self._PHASE_TO_NODE.get(phase, "journey_complete")
        return {"next_action": next_node}

    async def _node_symptom_analysis(self, state: PatientJourneyState) -> dict:
        from app.agents.symptom_agent import run_symptom_analysis

        symptoms = state.get("symptoms", [])
        if not symptoms:
            return {"symptom_analysis": {}, "current_phase": "appointment"}

        latest = symptoms[-1]
        symptom_text = latest.get("description", "")
        try:
            result = run_symptom_analysis(symptom_text, {"symptoms": symptoms})
            analysis_dict = result.model_dump()
        except Exception as exc:
            logger.error("Symptom analysis failed: %s", exc)
            analysis_dict = {"error": str(exc)}

        return {"symptom_analysis": analysis_dict, "current_phase": "appointment"}

    async def _node_appointment_coordination(self, state: PatientJourneyState) -> dict:
        db = self._db
        if db is None:
            return {"current_phase": "prescription"}

        appointments = state.get("appointments", [])
        symptom_analysis = state.get("symptom_analysis") or {}
        should_see_doctor = symptom_analysis.get("should_see_doctor", False)

        # Check for upcoming appointments
        has_upcoming = any(
            a.get("status") in ("pending", "confirmed") for a in appointments
        )

        if should_see_doctor and not has_upcoming:
            try:
                await notification_service.create_notification(
                    db,
                    user_id=state["patient_id"],
                    title="Doctor Visit Recommended",
                    message=(
                        "Based on your symptoms, you should schedule an appointment "
                        "with a doctor soon."
                    ),
                )
            except Exception as exc:
                logger.warning("Could not create appointment notification: %s", exc)

        return {"current_phase": "prescription"}

    async def _node_prescription_processing(self, state: PatientJourneyState) -> dict:
        from app.agents.prescription_agent import run_prescription_analysis

        prescriptions = state.get("prescriptions", [])
        unverified = [p for p in prescriptions if not p.get("is_verified", False)]

        for rx in unverified:
            ocr_text = rx.get("raw_ocr_text") or ""
            if not ocr_text:
                continue
            try:
                result = run_prescription_analysis(ocr_text)
                rx["_structured_analysis"] = result.model_dump()
            except Exception as exc:
                logger.error("Prescription analysis failed: %s", exc)
                rx["_structured_analysis"] = {"error": str(exc)}

        return {"prescriptions": prescriptions, "current_phase": "medication"}

    async def _node_medication_monitoring(self, state: PatientJourneyState) -> dict:
        from app.agents.medication_agent import run_medication_reminders

        db = self._db
        medications = state.get("medications", [])
        patient_id = state["patient_id"]

        try:
            reminders = run_medication_reminders(medications, patient_name=patient_id)
            if db is not None:
                for reminder in reminders:
                    try:
                        await notification_service.create_notification(
                            db,
                            user_id=patient_id,
                            title=f"Medication Reminder: {reminder.medication_name}",
                            message=reminder.message,
                        )
                    except Exception as exc:
                        logger.warning("Could not create med reminder: %s", exc)
        except Exception as exc:
            logger.error("Medication monitoring failed: %s", exc)

        return {"current_phase": "insurance"}

    async def _node_insurance_coordination(self, state: PatientJourneyState) -> dict:
        from app.agents.insurance_agent import run_claim_assessment

        claims = state.get("claims", [])
        db = self._db

        for claim in claims:
            if claim.get("status") != "pending":
                continue
            try:
                result = run_claim_assessment(
                    claim_data=claim,
                    policy_data=claim.get("_policy", {}),
                    medical_data={"symptoms": state.get("symptoms", [])},
                )
                claim["_eligibility"] = result.model_dump()
            except Exception as exc:
                logger.error("Claim assessment failed: %s", exc)
                claim["_eligibility"] = {"error": str(exc)}

        return {"claims": claims, "current_phase": "completed"}

    async def _node_journey_complete(self, state: PatientJourneyState) -> dict:
        db = self._db
        patient_id = state["patient_id"]

        if db is not None:
            try:
                await notification_service.create_notification(
                    db,
                    user_id=patient_id,
                    title="Journey Update Complete",
                    message=(
                        "Your healthcare journey has been reviewed and updated. "
                        "Check the app for the latest information."
                    ),
                )
                await journey_service.advance_phase(db, patient_id, "completed")
            except Exception as exc:
                logger.warning("Could not complete journey: %s", exc)

        return {"current_phase": "completed"}

    # ------------------------------------------------------------------
    # Graph builder
    # ------------------------------------------------------------------

    def _build_graph(self) -> StateGraph:
        orchestrator = self

        def _route_conditional(state: PatientJourneyState) -> str:
            return state.get("next_action") or "journey_complete"

        # Wrap async node methods as sync for LangGraph (it handles async internally)
        graph: StateGraph = StateGraph(PatientJourneyState)

        graph.add_node("route", orchestrator._node_route)
        graph.add_node("symptom_analysis", orchestrator._node_symptom_analysis)
        graph.add_node("appointment_coordination", orchestrator._node_appointment_coordination)
        graph.add_node("prescription_processing", orchestrator._node_prescription_processing)
        graph.add_node("medication_monitoring", orchestrator._node_medication_monitoring)
        graph.add_node("insurance_coordination", orchestrator._node_insurance_coordination)
        graph.add_node("journey_complete", orchestrator._node_journey_complete)

        graph.add_edge(START, "route")
        graph.add_conditional_edges(
            "route",
            _route_conditional,
            {
                "symptom_analysis": "symptom_analysis",
                "appointment_coordination": "appointment_coordination",
                "prescription_processing": "prescription_processing",
                "medication_monitoring": "medication_monitoring",
                "insurance_coordination": "insurance_coordination",
                "journey_complete": "journey_complete",
            },
        )

        # Each specialist node routes back through the router
        for node in [
            "symptom_analysis",
            "appointment_coordination",
            "prescription_processing",
            "medication_monitoring",
            "insurance_coordination",
        ]:
            graph.add_edge(node, "route")

        graph.add_edge("journey_complete", END)
        return graph

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    async def run(
        self, patient_id: str, db: AsyncSession
    ) -> PatientJourneyState:
        """
        Load patient data, build the graph, run it, and return the final state.
        """
        self._db = db

        # Load data from service layer
        try:
            symptoms_raw = await symptom_service.get_history(db, patient_id)
            symptoms = [
                {
                    "id": r["symptom"].id if hasattr(r.get("symptom"), "id") else "",
                    "description": r["symptom"].description if hasattr(r.get("symptom"), "description") else "",
                    "severity": r["symptom"].severity if hasattr(r.get("symptom"), "severity") else None,
                    "reported_at": str(r["symptom"].reported_at) if hasattr(r.get("symptom"), "reported_at") else "",
                }
                for r in (symptoms_raw or [])
            ]
        except Exception:
            symptoms = []

        try:
            appointments_raw = await appointment_service.list_for_patient(db, patient_id)
            appointments = _safe_list(appointments_raw)
        except Exception:
            appointments = []

        try:
            prescriptions_raw = await prescription_service.list_by_patient(db, patient_id)
            prescriptions = _safe_list(prescriptions_raw)
        except Exception:
            prescriptions = []

        try:
            medications_raw = await medication_service.list_schedules(db, patient_id)
            medications = _safe_list(medications_raw)
        except Exception:
            medications = []

        try:
            claims_raw = await insurance_service.list_claims_for_patient(db, patient_id)
            claims = _safe_list(claims_raw)
        except Exception:
            claims = []

        # Determine starting phase
        try:
            journey = await journey_service.get_or_create_journey(db, patient_id)
            current_phase = journey.current_phase or "intake"
        except Exception:
            current_phase = "intake"

        initial_state: PatientJourneyState = {
            "patient_id": patient_id,
            "current_phase": current_phase,
            "symptoms": symptoms,
            "symptom_analysis": None,
            "appointments": appointments,
            "prescriptions": prescriptions,
            "medications": medications,
            "claims": claims,
            "messages": [],
            "next_action": None,
            "error": None,
        }

        graph = self._build_graph()
        compiled = graph.compile()

        final_state: PatientJourneyState = await compiled.ainvoke(
            initial_state,
            config={"recursion_limit": 25},
        )
        return final_state
