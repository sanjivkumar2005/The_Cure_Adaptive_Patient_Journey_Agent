import logging
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.symptom_agent import run_symptom_analysis
from app.database import get_db
from app.models.symptom import SymptomAnalysis
from app.schemas.symptom import SymptomAnalysisOut, SymptomCreate, SymptomOut
from app.security.rbac import require_role
from app.services import journey_service, symptom_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/symptoms", tags=["symptoms"])


@router.post("", response_model=SymptomOut, status_code=201)
async def report_symptom(
    data: SymptomCreate,
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    symptom = await symptom_service.create_symptom(db, current_user.id, data)

    # Run AI triage synchronously so the patient gets immediate actionable results
    combined_text = data.description
    if data.selected_symptoms:
        combined_text = f"{', '.join(data.selected_symptoms)}. {data.description}"
    if data.duration:
        combined_text += f" (Duration: {data.duration})"

    result = run_symptom_analysis(
        combined_text,
        {"language": data.language_used},
        severity_score=symptom.severity_score or 5,
    )

    analysis = SymptomAnalysis(
        symptom_id=symptom.id,
        agent_assessment=result.assessment,
        recommended_actions=result.recommended_actions,
        urgency_level=result.urgency_level,
        recommended_specialty=result.specialisation_needed,
        emergency_warning=result.emergency_warning,
    )
    db.add(analysis)
    symptom.ai_assessment = result.model_dump()
    await db.commit()
    await db.refresh(analysis)

    # Advance journey state quietly
    try:
        await journey_service.advance_phase(db, current_user.id, "appointment")
    except Exception:
        pass

    docs, hosps = await symptom_service.get_matching_doctors_and_hospitals(
        db, result.specialisation_needed
    )

    return SymptomOut(
        id=str(symptom.id),
        patient_id=str(symptom.patient_id),
        description=symptom.description,
        severity=symptom.severity_score or symptom.severity,
        severity_score=symptom.severity_score,
        duration=symptom.duration,
        selected_symptoms=list(symptom.selected_symptoms or []),
        reported_at=symptom.reported_at,
        voice_input_used=symptom.voice_input_used,
        language_used=symptom.language_used,
        analysis=SymptomAnalysisOut.model_validate(analysis),
        recommended_doctors=docs,
        recommended_hospitals=hosps,
    )


@router.get("/my-history", response_model=List[SymptomOut])
async def my_history(
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    rows = await symptom_service.get_history(db, current_user.id)
    out = []
    for row in rows:
        s = row["symptom"]
        a = row["analysis"]
        out.append(
            SymptomOut(
                id=str(s.id),
                patient_id=str(s.patient_id),
                description=s.description,
                severity=s.severity_score or s.severity,
                severity_score=s.severity_score,
                duration=s.duration,
                selected_symptoms=list(s.selected_symptoms or []),
                reported_at=s.reported_at,
                voice_input_used=s.voice_input_used,
                language_used=s.language_used,
                analysis=SymptomAnalysisOut.model_validate(a) if a else None,
            )
        )
    return out
