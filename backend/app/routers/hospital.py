"""Hospital-specific dashboard endpoints used by the React web frontend."""
from datetime import datetime, timedelta, timezone
from typing import List

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.appointment import Appointment
from app.models.hospital import Doctor
from app.models.prescription import Prescription
from app.models.users import PatientProfile
from app.security.rbac import require_role

router = APIRouter(prefix="/api/hospital", tags=["hospital"])


class HospitalDashboardStats(BaseModel):
    today_appointments: int
    active_patients: int
    pending_prescriptions: int
    doctors_available: int


class WeeklyAppointmentData(BaseModel):
    day: str
    count: int


@router.get("/dashboard/stats", response_model=HospitalDashboardStats)
async def dashboard_stats(
    current_user=Depends(require_role("hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    today_appts_result = await db.execute(
        select(func.count()).select_from(Appointment).where(
            Appointment.scheduled_at >= today_start,
            Appointment.scheduled_at < today_end,
        )
    )
    today_appointments = today_appts_result.scalar() or 0

    active_patients_result = await db.execute(
        select(func.count()).select_from(PatientProfile)
    )
    active_patients = active_patients_result.scalar() or 0

    pending_rx_result = await db.execute(
        select(func.count()).select_from(Prescription).where(
            Prescription.is_verified == False
        )
    )
    pending_prescriptions = pending_rx_result.scalar() or 0

    doctors_result = await db.execute(
        select(func.count()).select_from(Doctor).where(Doctor.is_available == True)
    )
    doctors_available = doctors_result.scalar() or 0

    return HospitalDashboardStats(
        today_appointments=today_appointments,
        active_patients=active_patients,
        pending_prescriptions=pending_prescriptions,
        doctors_available=doctors_available,
    )


@router.get("/dashboard/weekly-appointments", response_model=List[WeeklyAppointmentData])
async def weekly_appointments(
    current_user=Depends(require_role("hospital_staff")),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    week_start = now - timedelta(days=6)

    result = await db.execute(
        select(Appointment).where(Appointment.scheduled_at >= week_start)
    )
    appointments = result.scalars().all()

    # Build day-label to count map
    days_map: dict[str, int] = {}
    for i in range(7):
        day = week_start + timedelta(days=i)
        label = day.strftime("%a")
        days_map[label] = 0

    for appt in appointments:
        if appt.scheduled_at:
            # Handle both timezone-aware and naive datetimes
            dt = appt.scheduled_at
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            label = dt.strftime("%a")
            if label in days_map:
                days_map[label] += 1

    return [WeeklyAppointmentData(day=day, count=count) for day, count in days_map.items()]


@router.get("/doctors", response_model=List[dict])
async def list_doctors(
    current_user=Depends(require_role("hospital_staff", "patient")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Doctor))
    doctors = result.scalars().all()
    return [
        {
            "id": d.id,
            "user_id": d.user_id,
            "hospital_id": d.hospital_id,
            "specialisation": d.specialisation,
            "license_number": d.license_number,
            "is_available": d.is_available,
        }
        for d in doctors
    ]
