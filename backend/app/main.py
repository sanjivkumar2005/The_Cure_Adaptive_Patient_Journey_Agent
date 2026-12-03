import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.database import engine
from app.routers import (
    auth, patients, symptoms, appointments, prescriptions,
    medications, insurance, notifications, journey, ocr,
)
from app.routers import hospital as hospital_router
from app.routers import doctors as doctors_router

logger = logging.getLogger(__name__)

app = FastAPI(
    title="THE CURE API",
    version="1.0.0",
    description="Autonomous Patient Journey Agent – APJA backend",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://10.0.2.2:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routers
app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(symptoms.router)
app.include_router(appointments.router)
app.include_router(prescriptions.router)
app.include_router(medications.router)
app.include_router(insurance.router)
app.include_router(notifications.router)
app.include_router(journey.router)
app.include_router(ocr.router)
app.include_router(hospital_router.router)
app.include_router(doctors_router.router)


@app.on_event("startup")
async def startup_event():
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        logger.info("Database connection verified")
    except Exception as exc:
        logger.warning("Database not reachable at startup: %s", exc)


@app.get("/health")
async def health_check():
    return {"status": "ok"}
