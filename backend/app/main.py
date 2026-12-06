import logging
import traceback
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text

from app.config import settings
from app.database import engine
from app.routers import (
    auth, patients, symptoms, appointments, prescriptions,
    medications, insurance, notifications, journey, ocr,
)
from app.routers import hospital as hospital_router
from app.routers import doctors as doctors_router

logger = logging.getLogger(__name__)

_PLACEHOLDER_SECRET = "change_me_to_a_long_random_secret"


def _validate_config() -> None:
    secret = settings.JWT_SECRET
    if secret == _PLACEHOLDER_SECRET or len(secret) < 32:
        raise RuntimeError(
            "JWT_SECRET must be set to a random string of at least 32 characters. "
            "Copy backend/.env.example to backend/.env and set a strong value."
        )


@asynccontextmanager
async def lifespan(application: FastAPI):
    _validate_config()
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        logger.info("Database connection verified")
    except Exception as exc:
        logger.warning("Database not reachable at startup: %s", exc)
    yield


app = FastAPI(
    title="THE CURE API",
    version="1.1.0",
    description="Autonomous Patient Journey Agent – APJA backend",
    lifespan=lifespan,
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(
        "Unhandled exception on %s %s:\n%s",
        request.method, request.url.path,
        traceback.format_exc(),
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Please check server logs."},
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://localhost:8080",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        "http://10.0.2.2:8000",
        "*",
    ],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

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


@app.get("/api/files/{bucket}/{filename}")
async def serve_local_upload(bucket: str, filename: str):
    """Serve locally cached uploads when Supabase Storage signed URL is not used."""
    if ".." in bucket or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid path")
    file_path = Path(settings.UPLOAD_DIR) / bucket / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(file_path)


@app.get("/health")
async def health_check():
    return {"status": "ok"}
