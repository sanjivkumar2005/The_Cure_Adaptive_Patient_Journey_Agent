"""
Medication Reminder Agent.

Rule-based next-dose computation; LLM is used only to generate the
patient-facing reminder message.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.agents.llm import get_llm


# ---------------------------------------------------------------------------
# Output schema
# ---------------------------------------------------------------------------

class MedicationReminderOutput(BaseModel):
    schedule_id: str
    patient_id: str
    medication_name: str
    next_dose_time: datetime
    message: str


# ---------------------------------------------------------------------------
# Frequency → interval mapping
# ---------------------------------------------------------------------------

_FREQ_INTERVALS: dict[str, timedelta] = {
    "once daily": timedelta(hours=24),
    "twice daily": timedelta(hours=12),
    "three times daily": timedelta(hours=8),
    "four times daily": timedelta(hours=6),
}


def _parse_interval(frequency: str) -> timedelta:
    """Return the dose interval for a given frequency string."""
    lower = (frequency or "").lower().strip()
    if lower in _FREQ_INTERVALS:
        return _FREQ_INTERVALS[lower]

    # Handle 'every X hours'
    if lower.startswith("every") and "hour" in lower:
        parts = lower.split()
        for part in parts:
            if part.isdigit():
                return timedelta(hours=int(part))

    # Default fallback: once daily
    return timedelta(hours=24)


def _compute_next_dose(
    frequency: str,
    start_date: object,  # date | datetime | str | None
    end_date: object,    # date | datetime | str | None
) -> datetime:
    """
    Compute the next dose time after now within the schedule window.

    Returns a datetime in UTC.  If the window has passed, returns a dose
    time 24 h in the future so callers always get a valid future timestamp.
    """
    now = datetime.now(timezone.utc)
    interval = _parse_interval(frequency)

    # Normalise start_date to aware datetime
    if start_date is None:
        window_start = now
    elif isinstance(start_date, datetime):
        if start_date.tzinfo is None:
            window_start = start_date.replace(tzinfo=timezone.utc)
        else:
            window_start = start_date
    else:
        # date object or ISO string
        try:
            from datetime import date as _date
            if isinstance(start_date, _date):
                window_start = datetime(
                    start_date.year, start_date.month, start_date.day,
                    tzinfo=timezone.utc
                )
            else:
                window_start = datetime.fromisoformat(str(start_date)).replace(
                    tzinfo=timezone.utc
                )
        except (ValueError, AttributeError):
            window_start = now

    # Normalise end_date to aware datetime
    if end_date is None:
        window_end = now + timedelta(days=365)
    elif isinstance(end_date, datetime):
        if end_date.tzinfo is None:
            window_end = end_date.replace(tzinfo=timezone.utc)
        else:
            window_end = end_date
    else:
        try:
            from datetime import date as _date
            if isinstance(end_date, _date):
                window_end = datetime(
                    end_date.year, end_date.month, end_date.day,
                    tzinfo=timezone.utc
                )
            else:
                window_end = datetime.fromisoformat(str(end_date)).replace(
                    tzinfo=timezone.utc
                )
        except (ValueError, AttributeError):
            window_end = now + timedelta(days=365)

    # Walk forward from window_start in interval steps until we find a time > now
    candidate = window_start
    while candidate <= now:
        candidate += interval

    if candidate > window_end:
        # Window expired — return a sensible future time anyway
        return now + timedelta(hours=24)

    return candidate


def _generate_message(
    llm,
    medication_name: str,
    dosage: str,
    next_dose_time: datetime,
    language: str = "English",
) -> str:
    """Call the LLM to produce a friendly 1-sentence reminder."""
    time_str = next_dose_time.strftime("%I:%M %p UTC")
    messages = [
        SystemMessage(
            content=(
                "You are a helpful medical reminder assistant. "
                f"Generate a single friendly sentence reminding the patient to take their medication. "
                f"Use {language}."
            )
        ),
        HumanMessage(
            content=(
                f"Medication: {medication_name}, Dosage: {dosage}, "
                f"Next dose at: {time_str}."
            )
        ),
    ]
    response = llm.invoke(messages)
    return str(response.content).strip()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def run_medication_reminders(
    schedules: list[dict],
    patient_name: str,
    language: str = "English",
) -> list[MedicationReminderOutput]:
    """
    Generate reminder outputs for a list of medication schedule dicts.

    Each dict is expected to have keys matching MedicationSchedule model
    fields: id, patient_id, medication_name, dosage, frequency, start_date,
    end_date.
    """
    llm = get_llm()
    results: list[MedicationReminderOutput] = []

    for schedule in schedules:
        schedule_id = str(schedule.get("id", ""))
        patient_id = str(schedule.get("patient_id", ""))
        medication_name = str(schedule.get("medication_name", "unknown"))
        dosage = str(schedule.get("dosage") or "")
        frequency = str(schedule.get("frequency") or "once daily")
        start_date = schedule.get("start_date")
        end_date = schedule.get("end_date")

        next_dose = _compute_next_dose(frequency, start_date, end_date)
        message = _generate_message(llm, medication_name, dosage, next_dose, language)

        results.append(
            MedicationReminderOutput(
                schedule_id=schedule_id,
                patient_id=patient_id,
                medication_name=medication_name,
                next_dose_time=next_dose,
                message=message,
            )
        )

    return results
