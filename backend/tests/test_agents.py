"""
Tests for the AI agent modules.

The mock_llm fixture (defined in conftest.py) patches get_llm() so no
real Groq API calls are made.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_structured_llm(return_value):
    """Return a mock that behaves like llm.with_structured_output(...)."""
    structured = MagicMock()
    structured.invoke = MagicMock(return_value=return_value)
    return structured


# ---------------------------------------------------------------------------
# test_symptom_agent
# ---------------------------------------------------------------------------


def test_symptom_agent(monkeypatch):
    """run_symptom_analysis returns correct output; critical urgency forces should_see_doctor."""
    from app.agents.symptom_agent import SymptomAnalysisOutput

    high_output = SymptomAnalysisOutput(
        urgency_level="high",
        assessment="Patient shows signs of moderate distress.",
        recommended_actions=["Rest", "Drink fluids"],
        should_see_doctor=True,
        specialisation_needed="General Practitioner",
    )
    critical_output = SymptomAnalysisOutput(
        urgency_level="critical",
        assessment="Severe symptoms detected.",
        recommended_actions=["Go to ER"],
        should_see_doctor=False,  # agent must override this
        specialisation_needed=None,
    )

    # Patch get_llm to return a mock whose .with_structured_output returns our mock
    call_count = {"n": 0}

    def _get_llm_mock():
        m = MagicMock()

        def _with_structured(schema):
            call_count["n"] += 1
            if call_count["n"] == 1:
                return _make_structured_llm(high_output)
            return _make_structured_llm(critical_output)

        m.with_structured_output = _with_structured
        return m

    monkeypatch.setattr("app.agents.symptom_agent.get_llm", _get_llm_mock)

    from app.agents.symptom_agent import run_symptom_analysis

    # First call: high urgency
    result = run_symptom_analysis("headache and fever", {"age": 30})
    assert result.urgency_level == "high"
    assert result.should_see_doctor is True
    assert result.assessment is not None

    # Second call: critical urgency → should_see_doctor forced True
    result2 = run_symptom_analysis("chest pain and difficulty breathing", {})
    assert result2.urgency_level == "critical"
    assert result2.should_see_doctor is True
    assert "Seek emergency care immediately." in result2.recommended_actions


# ---------------------------------------------------------------------------
# test_prescription_agent
# ---------------------------------------------------------------------------


def test_prescription_agent(monkeypatch):
    """run_prescription_analysis returns MedicationItems; empty name triggers low confidence."""
    from app.agents.prescription_agent import MedicationItem, PrescriptionAnalysisOutput

    good_output = PrescriptionAnalysisOutput(
        medications=[
            MedicationItem(name="Paracetamol", dosage="500mg", frequency="twice daily"),
            MedicationItem(name="Amoxicillin", dosage="250mg", frequency="three times daily"),
        ],
        doctor_name="Dr. Smith",
        date="2024-01-15",
        diagnosis="Upper respiratory infection",
        notes=None,
        extraction_confidence=0.95,
    )
    bad_med_output = PrescriptionAnalysisOutput(
        medications=[
            MedicationItem(name="", dosage="10mg", frequency="once daily"),
        ],
        doctor_name=None,
        date=None,
        diagnosis=None,
        notes=None,
        extraction_confidence=0.9,
    )

    call_count = {"n": 0}

    def _get_llm_mock():
        m = MagicMock()

        def _with_structured(schema):
            call_count["n"] += 1
            if call_count["n"] == 1:
                return _make_structured_llm(good_output)
            return _make_structured_llm(bad_med_output)

        m.with_structured_output = _with_structured
        return m

    monkeypatch.setattr("app.agents.prescription_agent.get_llm", _get_llm_mock)

    from app.agents.prescription_agent import run_prescription_analysis

    # Good prescription
    result = run_prescription_analysis("Paracetamol 500mg twice daily\nAmoxicillin 250mg TID")
    assert len(result.medications) == 2
    assert result.medications[0].name == "Paracetamol"
    assert result.medications[1].name == "Amoxicillin"
    assert result.extraction_confidence >= 0.9

    # Prescription with empty medication name → confidence must drop to ≤ 0.5
    result2 = run_prescription_analysis("illegible text")
    assert result2.extraction_confidence <= 0.5


# ---------------------------------------------------------------------------
# test_medication_agent
# ---------------------------------------------------------------------------


def test_medication_agent(monkeypatch):
    """run_medication_reminders returns 2 outputs; next_dose_time is in the future."""
    today = date.today()
    tomorrow = today + timedelta(days=1)

    schedules = [
        {
            "id": "sched-001",
            "patient_id": "patient-001",
            "medication_name": "Metformin",
            "dosage": "500mg",
            "frequency": "twice daily",
            "start_date": today,
            "end_date": tomorrow,
        },
        {
            "id": "sched-002",
            "patient_id": "patient-001",
            "medication_name": "Lisinopril",
            "dosage": "10mg",
            "frequency": "once daily",
            "start_date": today,
            "end_date": tomorrow,
        },
    ]

    def _get_llm_mock():
        m = MagicMock()
        m.invoke = MagicMock(
            return_value=MagicMock(content="Remember to take your medication on time.")
        )
        return m

    monkeypatch.setattr("app.agents.medication_agent.get_llm", _get_llm_mock)

    from app.agents.medication_agent import run_medication_reminders

    results = run_medication_reminders(schedules, patient_name="Alice")
    assert len(results) == 2

    now = datetime.now(timezone.utc)
    for r in results:
        assert r.next_dose_time > now, f"{r.medication_name}: next_dose_time not in future"
        assert r.message


# ---------------------------------------------------------------------------
# test_insurance_agent
# ---------------------------------------------------------------------------


def test_insurance_agent(monkeypatch):
    """Expired policy → is_eligible=False without LLM; valid policy → LLM is called."""
    from app.agents.insurance_agent import _LLMAssessment

    llm_call_count = {"n": 0}
    mock_llm_assessment = _LLMAssessment(
        is_reasonable=True,
        confidence=0.85,
        reasons=["Claim amount is consistent with treatment."],
        recommended_amount=500.0,
        flags=[],
    )

    def _get_llm_mock():
        m = MagicMock()

        def _with_structured(schema):
            structured = MagicMock()

            def _invoke(messages):
                llm_call_count["n"] += 1
                return mock_llm_assessment

            structured.invoke = _invoke
            return structured

        m.with_structured_output = _with_structured
        return m

    monkeypatch.setattr("app.agents.insurance_agent.get_llm", _get_llm_mock)

    from app.agents.insurance_agent import run_claim_assessment

    # --- expired policy ---
    expired_policy = {
        "is_active": True,
        "coverage_type": "general",
        "valid_from": "2020-01-01",
        "valid_until": "2021-12-31",  # expired
    }
    claim_past = {
        "amount_claimed": 300.0,
        "submitted_at": "2024-06-01",
    }
    result_expired = run_claim_assessment(
        claim_data=claim_past,
        policy_data=expired_policy,
        medical_data={"diagnosis": "flu"},
    )
    assert result_expired.is_eligible is False
    # LLM should NOT have been called for the expired policy
    assert llm_call_count["n"] == 0

    # --- valid policy with reasonable claim ---
    valid_policy = {
        "is_active": True,
        "coverage_type": "general",
        "valid_from": "2024-01-01",
        "valid_until": "2025-12-31",
    }
    claim_valid = {
        "amount_claimed": 500.0,
        "submitted_at": "2024-06-01",
    }
    result_valid = run_claim_assessment(
        claim_data=claim_valid,
        policy_data=valid_policy,
        medical_data={"diagnosis": "flu"},
    )
    # LLM should have been called once for the valid policy
    assert llm_call_count["n"] == 1
    assert result_valid.is_eligible is True


# ---------------------------------------------------------------------------
# test_journey_orchestrator
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_journey_orchestrator(monkeypatch):
    """Orchestrator.run() completes; final state current_phase is updated."""
    from unittest.mock import AsyncMock, MagicMock, patch

    # Mock all sub-agent run functions
    mock_symptom_run = MagicMock(
        return_value=MagicMock(
            model_dump=lambda: {
                "urgency_level": "low",
                "assessment": "Minor symptoms.",
                "recommended_actions": ["Rest"],
                "should_see_doctor": False,
                "specialisation_needed": None,
            }
        )
    )
    mock_prescription_run = MagicMock(
        return_value=MagicMock(model_dump=lambda: {"medications": [], "extraction_confidence": 0.9})
    )
    mock_medication_run = MagicMock(return_value=[])
    mock_claim_run = MagicMock(
        return_value=MagicMock(model_dump=lambda: {"is_eligible": True, "confidence": 0.8, "reasons": [], "flags": []})
    )

    # Mock DB session and service calls
    mock_db = AsyncMock()

    async def _mock_get_history(db, patient_id):
        return []

    async def _mock_list_for_patient(db, patient_id):
        return []

    async def _mock_list_by_patient(db, patient_id):
        return []

    async def _mock_list_schedules(db, patient_id):
        return []

    async def _mock_list_claims(db, patient_id):
        return []

    async def _mock_get_or_create(db, patient_id):
        m = MagicMock()
        m.current_phase = "intake"
        return m

    async def _mock_advance_phase(db, patient_id, phase):
        pass

    async def _mock_create_notification(db, user_id, title, message):
        pass

    monkeypatch.setattr("app.agents.journey_orchestrator.symptom_service.get_history", _mock_get_history)
    monkeypatch.setattr("app.agents.journey_orchestrator.appointment_service.list_for_patient", _mock_list_for_patient)
    monkeypatch.setattr("app.agents.journey_orchestrator.prescription_service.list_by_patient", _mock_list_by_patient)
    monkeypatch.setattr("app.agents.journey_orchestrator.medication_service.list_schedules", _mock_list_schedules)
    monkeypatch.setattr("app.agents.journey_orchestrator.insurance_service.list_claims_for_patient", _mock_list_claims)
    monkeypatch.setattr("app.agents.journey_orchestrator.journey_service.get_or_create_journey", _mock_get_or_create)
    monkeypatch.setattr("app.agents.journey_orchestrator.journey_service.advance_phase", _mock_advance_phase)
    monkeypatch.setattr("app.agents.journey_orchestrator.notification_service.create_notification", _mock_create_notification)

    # Patch sub-agent functions
    monkeypatch.setattr("app.agents.symptom_agent.run_symptom_analysis", mock_symptom_run)
    monkeypatch.setattr("app.agents.prescription_agent.run_prescription_analysis", mock_prescription_run)
    monkeypatch.setattr("app.agents.medication_agent.run_medication_reminders", mock_medication_run)
    monkeypatch.setattr("app.agents.insurance_agent.run_claim_assessment", mock_claim_run)

    from app.agents.journey_orchestrator import JourneyOrchestrator

    orchestrator = JourneyOrchestrator()
    final_state = await orchestrator.run("test-patient-001", mock_db)

    assert final_state is not None
    assert final_state["current_phase"] == "completed"
