from typing import List, Tuple
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.hospital import Doctor, Hospital
from app.models.symptom import Symptom, SymptomAnalysis
from app.schemas.symptom import SymptomCreate


def _normalize_severity(severity) -> Tuple[str, int]:
    if severity is None:
        return ("moderate", 5)
    if isinstance(severity, int):
        score = max(1, min(severity, 10))
        if score <= 3:
            return ("mild", score)
        if score <= 6:
            return ("moderate", score)
        if score <= 8:
            return ("severe", score)
        return ("critical", score)
    s = str(severity).strip().lower()
    mapping = {"mild": 3, "low": 3, "moderate": 5, "medium": 5, "severe": 8, "high": 8, "critical": 10}
    if s in mapping:
        return (s if s in ("mild", "moderate", "severe", "critical") else "moderate", mapping[s])
    return ("moderate", 5)


async def create_symptom(db: AsyncSession, patient_id, data: SymptomCreate) -> Symptom:
    sev_label, sev_score = _normalize_severity(data.severity)
    symptom = Symptom(
        patient_id=patient_id,
        description=data.description,
        severity=sev_label,
        severity_score=sev_score,
        duration=data.duration,
        selected_symptoms=data.selected_symptoms or [],
        voice_input_used=data.voice_input_used,
        language_used=data.language_used or "en",
    )
    db.add(symptom)
    await db.commit()
    await db.refresh(symptom)
    return symptom


async def get_matching_doctors_and_hospitals(
    db: AsyncSession, specialty: str | None
) -> Tuple[List[dict], List[dict]]:
    q = (
        select(Doctor, Hospital)
        .join(Hospital, Hospital.id == Doctor.hospital_id)
        .where(Doctor.is_active == True, Doctor.is_available == True)  # noqa: E712
    )
    if specialty:
        spec_res = await db.execute(
            q.where(Doctor.specialisation.ilike(f"%{specialty}%")).limit(5)
        )
        rows = spec_res.all()
    else:
        rows = []

    if not rows:
        fallback_res = await db.execute(q.limit(5))
        rows = fallback_res.all()

    docs = []
    hosps_seen = {}
    for d, h in rows:
        docs.append({
            "id": str(d.id),
            "user_id": str(d.user_id),
            "full_name": d.full_name,
            "specialisation": d.specialisation,
            "qualification": d.qualification,
            "experience_years": d.experience_years,
            "consultation_fee": float(d.consultation_fee) if d.consultation_fee else None,
            "hospital_id": str(h.id),
            "hospital_name": h.name,
            "hospital_city": h.city,
        })
        if h.id not in hosps_seen:
            hosps_seen[h.id] = {
                "id": str(h.id),
                "name": h.name,
                "city": h.city,
                "address": h.address,
                "phone": h.phone,
            }
    return docs, list(hosps_seen.values())


async def get_history(db: AsyncSession, patient_id) -> List[dict]:
    result = await db.execute(
        select(Symptom)
        .where(Symptom.patient_id == patient_id)
        .order_by(Symptom.reported_at.desc())
    )
    symptoms = result.scalars().all()

    output = []
    for s in symptoms:
        analysis_result = await db.execute(
            select(SymptomAnalysis).where(SymptomAnalysis.symptom_id == s.id)
        )
        analysis = analysis_result.scalar_one_or_none()
        output.append({"symptom": s, "analysis": analysis})
    return output
