import logging

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.journey import JourneyPhaseUpdate, JourneyStateOut
from app.security.rbac import require_role
from app.services import journey_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/journey", tags=["journey"])


async def _run_orchestrator(patient_id: str):
    try:
        from app.agents.orchestrator import run_orchestrator  # type: ignore
        await run_orchestrator(patient_id)
    except ImportError:
        logger.warning("orchestrator agent not available yet — skipping for patient %s", patient_id)
    except Exception as exc:
        logger.error("Orchestrator failed for patient %s: %s", patient_id, exc)


@router.get("/my", response_model=JourneyStateOut)
async def my_journey(
    current_user=Depends(require_role("patient")),
    db: AsyncSession = Depends(get_db),
):
    return await journey_service.get_or_create_journey(db, current_user.id)


@router.put("/phase", response_model=JourneyStateOut)
async def advance_phase(
    data: JourneyPhaseUpdate,
    current_user=Depends(require_role("patient", "doctor", "hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    patient_id = current_user.id
    return await journey_service.advance_phase(db, patient_id, data.phase)


@router.post("/run", status_code=202)
async def run_journey(
    background_tasks: BackgroundTasks,
    current_user=Depends(require_role("patient")),
):
    background_tasks.add_task(_run_orchestrator, current_user.id)
    return {"status": "accepted", "message": "Journey orchestration queued"}
