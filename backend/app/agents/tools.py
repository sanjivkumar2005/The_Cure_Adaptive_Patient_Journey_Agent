"""
LangChain tool functions for the Journey Orchestrator.

Each tool accepts a patient_id and an injected db session.  The db session
is not passed through LangChain's tool-binding mechanism; callers inject it
at invocation time before dispatching to the tool.
"""

from __future__ import annotations

import json
from datetime import date, datetime

from langchain_core.tools import tool
from sqlalchemy.ext.asyncio import AsyncSession

from app.services import (
    appointment_service,
    insurance_service,
    medication_service,
    prescription_service,
    symptom_service,
)
from app.services import patient_service


def _serialise(obj: object) -> object:
    """Recursively convert objects to JSON-safe primitives."""
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {k: _serialise(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_serialise(i) for i in obj]
    if hasattr(obj, "__dict__"):
        return _serialise(vars(obj))
    return obj


def _to_json(value: object) -> str:
    return json.dumps(_serialise(value), default=str)


# ---------------------------------------------------------------------------
# Individual tool functions
# These are intentionally not decorated with @tool so the orchestrator can
# call them as plain async functions while also exposing them as tools when
# needed.  The agent layer calls them directly.
# ---------------------------------------------------------------------------


async def get_patient_profile(patient_id: str, db: AsyncSession) -> str:
    """Return the patient's full profile as a JSON string."""
    try:
        data = await patient_service.get_full_profile(db, patient_id)
        return _to_json(data)
    except Exception as exc:
        return json.dumps({"error": str(exc)})


async def get_symptom_history(patient_id: str, db: AsyncSession) -> str:
    """Return the patient's symptom history as a JSON string."""
    try:
        rows = await symptom_service.get_history(db, patient_id)
        return _to_json(rows)
    except Exception as exc:
        return json.dumps({"error": str(exc)})


async def get_appointments(patient_id: str, db: AsyncSession) -> str:
    """Return the patient's appointments as a JSON string."""
    try:
        appts = await appointment_service.list_for_patient(db, patient_id)
        return _to_json(appts)
    except Exception as exc:
        return json.dumps({"error": str(exc)})


async def get_prescriptions(patient_id: str, db: AsyncSession) -> str:
    """Return the patient's prescriptions as a JSON string."""
    try:
        rxs = await prescription_service.list_by_patient(db, patient_id)
        return _to_json(rxs)
    except Exception as exc:
        return json.dumps({"error": str(exc)})


async def get_medication_schedules(patient_id: str, db: AsyncSession) -> str:
    """Return the patient's medication schedules as a JSON string."""
    try:
        schedules = await medication_service.list_schedules(db, patient_id)
        return _to_json(schedules)
    except Exception as exc:
        return json.dumps({"error": str(exc)})


async def get_active_claims(patient_id: str, db: AsyncSession) -> str:
    """Return the patient's insurance claims as a JSON string."""
    try:
        claims = await insurance_service.list_claims_for_patient(db, patient_id)
        return _to_json(claims)
    except Exception as exc:
        return json.dumps({"error": str(exc)})
