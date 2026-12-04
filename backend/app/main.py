import logging
import traceback
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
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
    """Fail fast if the JWT secret is weak or still at its placeholder value."""
    secret = settings.JWT_SECRET
    if secret == _PLACEHOLDER_SECRET or len(secret) < 32:
        raise RuntimeError(
            "JWT_SECRET must be set to a random string of at least 32 characters. "
            "Copy backend/.env.example to backend/.env and set a strong value."
        )


@asynccontextmanager
async def lifespan(application: FastAPI):
    print("DEBUG: Lifespan starting...")
    _validate_config()
    print("DEBUG: Config validated")
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        logger.info("Database connection verified")
        print("DEBUG: Database connected")
    except Exception as exc:
        logger.warning("Database not reachable at startup: %s", exc)
        print(f"DEBUG: Database error: {exc}")
    print("DEBUG: Lifespan startup complete")
    yield
    print("DEBUG: Lifespan shutdown")


app = FastAPI(
    title="THE CURE API",
    version="1.0.0",
    description="Autonomous Patient Journey Agent – APJA backend",
    lifespan=lifespan,
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(
        "Unhandled exception on %s %s:\n%s",
        request.method, request.url.path,
        traceback.format_exc()
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error": str(exc)}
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


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.get("/debug/routes")
async def debug_routes():
    """Debug endpoint to show all registered routes"""
    routes = []
    for route in app.routes:
        if hasattr(route, 'methods') and hasattr(route, 'path'):
            routes.append({
                "path": route.path,
                "methods": list(route.methods),
                "name": route.name if hasattr(route, 'name') else None
            })
    return {"total_routes": len(app.routes), "routes": routes}


@app.post("/test-post")
async def test_post(data: dict):
    return {"received": data}
