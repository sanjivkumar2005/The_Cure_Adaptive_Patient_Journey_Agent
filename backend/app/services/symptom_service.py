from typing import List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.symptom import Symptom, SymptomAnalysis
from app.schemas.symptom import SymptomCreate


async def create_symptom(db: AsyncSession, patient_id: str, data: SymptomCreate) -> Symptom:
    symptom = Symptom(
        patient_id=patient_id,
        description=data.description,
        severity=data.severity,
        voice_input_used=data.voice_input_used,
        language_used=data.language_used,
    )
    db.add(symptom)
    await db.commit()
    await db.refresh(symptom)
    return symptom


async def get_history(db: AsyncSession, patient_id: str) -> List[dict]:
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
