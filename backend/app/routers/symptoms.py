import logging
from typing import List

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.symptom import SymptomCreate, SymptomOut
from app.security.rbac import require_role
from app.services import symptom_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/symptoms", tags=["symptoms"])


async def _run_analysis(symptom_id: str, symptom_text: str):
    from app.database import AsyncSessionLocal
    from app.agents.symptom_agent import run_symptom_analysis
    from app.models.symptom import SymptomAnalysis
    try:
        result = run_symptom_analysis(symptom_text, {})
        async with AsyncSessionLocal() as db:
            analysis = SymptomAnalysis(
                symptom_id=symptom_id,
                agent_assessment=result.assessment,
                recommended_actions=result.recommended_actions,
                urgency_level=result.urgency_level,
            )
            db.add(analysis)
            await db.commit()
    except Exception as exc:
        logger.error("Symptom analysis failed for %s: %s", symptom_id, exc)


@router.post("", response_model=SymptomOut, status_code=201)
async def report_symptom(
    data: SymptomCreate,
    background_tasks: BackgroundTasks,
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    symptom = await symptom_service.create_symptom(db, current_user.id, data)
    background_tasks.add_task(_run_analysis, symptom.id, symptom.description)
    return SymptomOut(
        id=symptom.id,
        patient_id=symptom.patient_id,
        description=symptom.description,
        severity=symptom.severity,
        reported_at=symptom.reported_at,
        voice_input_used=symptom.voice_input_used,
        language_used=symptom.language_used,
        analysis=None,
    )


@router.get("/my-history", response_model=List[SymptomOut])
async def my_history(
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    rows = await symptom_service.get_history(db, current_user.id)
    return [
        SymptomOut(
            id=row["symptom"].id,
            patient_id=row["symptom"].patient_id,
            description=row["symptom"].description,
            severity=row["symptom"].severity,
            reported_at=row["symptom"].reported_at,
            voice_input_used=row["symptom"].voice_input_used,
            language_used=row["symptom"].language_used,
            analysis=row["analysis"],
        )
        for row in rows
    ]
