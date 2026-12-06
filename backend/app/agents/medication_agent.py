"""
Medication Reminder & Side-Effect Q&A Agent.

Rule-based next-dose computation; LLM is used only to generate the
patient-facing reminder message or answer patient medication side-effect questions
with conservative safety guidance.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel

from app.agents.llm import get_llm

logger = logging.getLogger(__name__)


class MedicationReminderOutput(BaseModel):
    schedule_id: str
    patient_id: str
    medication_name: str
    next_dose_time: datetime
    message: str


_FREQ_INTERVALS: dict[str, timedelta] = {
    "once daily": timedelta(hours=24),
    "twice daily": timedelta(hours=12),
    "three times daily": timedelta(hours=8),
    "four times daily": timedelta(hours=6),
}


def _parse_interval(frequency: str) -> timedelta:
    lower = (frequency or "").lower().strip()
    if lower in _FREQ_INTERVALS:
        return _FREQ_INTERVALS[lower]

    if lower.startswith("every") and "hour" in lower:
        for part in lower.split():
            if part.isdigit():
                return timedelta(hours=int(part))

    return timedelta(hours=24)


def _compute_next_dose(
    frequency: str,
    start_date: object,
    end_date: object,
) -> datetime:
    now = datetime.now(timezone.utc)
    interval = _parse_interval(frequency)

    if start_date is None:
        window_start = now
    elif isinstance(start_date, datetime):
        window_start = start_date if start_date.tzinfo else start_date.replace(tzinfo=timezone.utc)
    else:
        try:
            from datetime import date as _date
            if isinstance(start_date, _date):
                window_start = datetime(
                    start_date.year, start_date.month, start_date.day, tzinfo=timezone.utc
                )
            else:
                window_start = datetime.fromisoformat(str(start_date)).replace(tzinfo=timezone.utc)
        except (ValueError, AttributeError):
            window_start = now

    if end_date is None:
        window_end = now + timedelta(days=365)
    elif isinstance(end_date, datetime):
        window_end = end_date if end_date.tzinfo else end_date.replace(tzinfo=timezone.utc)
    else:
        try:
            from datetime import date as _date
            if isinstance(end_date, _date):
                window_end = datetime(
                    end_date.year, end_date.month, end_date.day, tzinfo=timezone.utc
                )
            else:
                window_end = datetime.fromisoformat(str(end_date)).replace(tzinfo=timezone.utc)
        except (ValueError, AttributeError):
            window_end = now + timedelta(days=365)

    candidate = window_start
    while candidate <= now:
        candidate += interval

    if candidate > window_end:
        return now + timedelta(hours=24)
    return candidate


def _generate_message(
    llm,
    medication_name: str,
    dosage: str,
    next_dose_time: datetime,
    language: str = "English",
) -> str:
    time_str = next_dose_time.strftime("%I:%M %p UTC")
    messages = [
        SystemMessage(
            content=(
                "You are a helpful medical reminder assistant. "
                "Generate a single friendly sentence reminding the patient to take their medication. "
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


def run_medication_reminders(
    schedules: list[dict],
    patient_name: str,
    language: str = "English",
) -> list[MedicationReminderOutput]:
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


def answer_side_effect_question(
    medication_name: str,
    question: str,
    language: str = "en",
) -> dict:
    """Answer patient questions about possible medication side effects safely."""
    lang_label = "Tamil" if str(language).startswith("ta") else "English"
    disclaimer = (
        "இது மருத்துவ ஆலோசனை அல்ல. மருந்து அளவை மாற்றும் முன் உங்கள் மருத்துவரை அணுகவும்."
        if lang_label == "Tamil"
        else "This is informational guidance only, not medical advice. Never alter your prescribed dose without consulting your doctor."
    )
    emergency_signs = [
        "Difficulty breathing or swelling of face/throat",
        "Severe rash, hives, or blistering",
        "Chest pain, fainting, or severe dizziness",
    ]
    try:
        llm = get_llm()
        messages = [
            SystemMessage(
                content=(
                    f"You are a clinical pharmacist assistant answering in {lang_label}. "
                    "Explain possible common side effects and warning signs for the requested medication concisely. "
                    "Never advise stopping or changing the prescribed dose on one's own — advise contacting the prescribing doctor."
                )
            ),
            HumanMessage(content=f"Medication: {medication_name}\nPatient question: {question}"),
        ]
        resp = llm.invoke(messages)
        return {
            "medication_name": medication_name,
            "answer": str(resp.content).strip(),
            "disclaimer": disclaimer,
            "seek_emergency_if": emergency_signs,
        }
    except Exception as exc:
        logger.warning("Medication Q&A LLM unavailable (%s); returning safe fallback", exc)
        return {
            "medication_name": medication_name,
            "answer": (
                f"For {medication_name}, mild stomach upset, drowsiness, or headache can occur with some medications. "
                "Please follow your prescribed schedule and consult your prescribing doctor or pharmacist regarding your specific symptom: "
                f"'{question}'."
            ),
            "disclaimer": disclaimer,
            "seek_emergency_if": emergency_signs,
        }
