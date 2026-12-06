"""Hospital discovery & Hospital-admin management endpoints."""

from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import HospitalContext, get_current_user, require_hospital_context
from app.models.appointment import Appointment
from app.models.hospital import Doctor, Hospital
from app.models.insurance import Claim, InsuranceCompany, PatientInsurance
from app.models.prescription import Prescription
from app.models.users import PatientProfile
from app.schemas.doctor import DoctorOut, HospitalOut, HospitalUpdate
from app.schemas.insurance import ClaimCreate, ClaimOut, PatientInsuranceOut
from app.security.rbac import require_role
from app.services import doctor_service, insurance_service, patient_service

router = APIRouter(tags=["hospital"])


class HospitalDashboardStats(BaseModel):
    total_patients: int
    total_doctors: int
    active_doctors: int
    doctors_available: int
    active_patients: int
    today_appointments: int
    pending_appointments: int
    completed_appointments: int
    pending_prescriptions: int
    pending_insurance_claims: int
    total_insurance_claims: int


class WeeklyAppointmentData(BaseModel):
    day: str
    count: int


class MonthlyTrendData(BaseModel):
    month: str
    appointments: int
    patients: int


# ── Public / Patient Hospital Discovery ──────────────────────────────────────

@router.get("/api/hospitals", response_model=List[HospitalOut])
async def list_hospitals(
    search: Optional[str] = Query(None),
    city: Optional[str] = Query(None),
    department: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    q = select(Hospital).where(Hospital.is_active == True)  # noqa: E712
    if city:
        q = q.where(Hospital.city.ilike(f"%{city}%"))
    if search:
        q = q.where(
            or_(
                Hospital.name.ilike(f"%{search}%"),
                Hospital.city.ilike(f"%{search}%"),
                Hospital.address.ilike(f"%{search}%"),
            )
        )
    hospitals = (await db.execute(q.order_by(Hospital.name))).scalars().all()

    # Count doctors per hospital
    doc_counts_res = await db.execute(
        select(Doctor.hospital_id, Doctor.is_active, func.count())
        .group_by(Doctor.hospital_id, Doctor.is_active)
    )
    active_map: dict = {}
    total_map: dict = {}
    for hid, is_act, cnt in doc_counts_res.all():
        total_map[hid] = total_map.get(hid, 0) + cnt
        if is_act:
            active_map[hid] = active_map.get(hid, 0) + cnt

    out: List[HospitalOut] = []
    for h in hospitals:
        depts = list(h.departments or [])
        if department and not any(department.lower() in d.lower() for d in depts):
            continue
        out.append(
            HospitalOut(
                id=str(h.id),
                name=h.name,
                registration_number=h.registration_number,
                address=h.address,
                city=h.city,
                phone=h.phone,
                email=h.email,
                description=h.description,
                departments=depts,
                facilities=list(h.facilities or []),
                operating_hours=dict(h.operating_hours or {}),
                logo_url=h.logo_url,
                is_active=h.is_active,
                active_doctors_count=active_map.get(h.id, 0),
                total_doctors_count=total_map.get(h.id, 0),
            )
        )
    return out


@router.get("/api/hospitals/{hospital_id}")
async def get_hospital_detail(
    hospital_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    h = (await db.execute(select(Hospital).where(Hospital.id == hospital_id))).scalar_one_or_none()
    if not h:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hospital not found")

    doctors = await doctor_service.list_doctors_for_hospital(
        db,
        h.id,
        active_only=True if current_user.role == "patient" else None,
    )
    return {
        "hospital": HospitalOut(
            id=str(h.id),
            name=h.name,
            registration_number=h.registration_number,
            address=h.address,
            city=h.city,
            phone=h.phone,
            email=h.email,
            description=h.description,
            departments=list(h.departments or []),
            facilities=list(h.facilities or []),
            operating_hours=dict(h.operating_hours or {}),
            logo_url=h.logo_url,
            is_active=h.is_active,
            active_doctors_count=sum(1 for d in doctors if d.is_active),
            total_doctors_count=len(doctors),
        ),
        "doctors": doctors,
    }


# ── Hospital Admin Endpoints ─────────────────────────────────────────────────

@router.get("/api/hospital/profile", response_model=HospitalOut)
async def get_my_hospital_profile(
    current_user=Depends(require_role("hospital_staff", "doctor")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    h = (await db.execute(select(Hospital).where(Hospital.id == ctx.hospital_id))).scalar_one_or_none()
    if not h:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hospital not found")
    docs = await doctor_service.list_doctors_for_hospital(db, h.id)
    return HospitalOut(
        id=str(h.id),
        name=h.name,
        registration_number=h.registration_number,
        address=h.address,
        city=h.city,
        phone=h.phone,
        email=h.email,
        description=h.description,
        departments=list(h.departments or []),
        facilities=list(h.facilities or []),
        operating_hours=dict(h.operating_hours or {}),
        logo_url=h.logo_url,
        is_active=h.is_active,
        active_doctors_count=sum(1 for d in docs if d.is_active),
        total_doctors_count=len(docs),
    )


@router.put("/api/hospital/profile", response_model=HospitalOut)
async def update_my_hospital_profile(
    data: HospitalUpdate,
    current_user=Depends(require_role("hospital_staff")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    h = (await db.execute(select(Hospital).where(Hospital.id == ctx.hospital_id))).scalar_one_or_none()
    if not h:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hospital not found")
    for field, val in data.model_dump(exclude_none=True).items():
        setattr(h, field, val)
    await db.commit()
    await db.refresh(h)
    docs = await doctor_service.list_doctors_for_hospital(db, h.id)
    return HospitalOut(
        id=str(h.id),
        name=h.name,
        registration_number=h.registration_number,
        address=h.address,
        city=h.city,
        phone=h.phone,
        email=h.email,
        description=h.description,
        departments=list(h.departments or []),
        facilities=list(h.facilities or []),
        operating_hours=dict(h.operating_hours or {}),
        logo_url=h.logo_url,
        is_active=h.is_active,
        active_doctors_count=sum(1 for d in docs if d.is_active),
        total_doctors_count=len(docs),
    )


@router.get("/api/hospital/dashboard/stats", response_model=HospitalDashboardStats)
async def dashboard_stats(
    current_user=Depends(require_role("hospital_staff", "doctor")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    hospital_id = ctx.hospital_id
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)

    today_appointments = (
        await db.execute(
            select(func.count()).select_from(Appointment).where(
                Appointment.hospital_id == hospital_id,
                Appointment.scheduled_at >= today_start,
                Appointment.scheduled_at < today_end,
            )
        )
    ).scalar() or 0

    pending_appointments = (
        await db.execute(
            select(func.count()).select_from(Appointment).where(
                Appointment.hospital_id == hospital_id,
                Appointment.status == "pending",
            )
        )
    ).scalar() or 0

    completed_appointments = (
        await db.execute(
            select(func.count()).select_from(Appointment).where(
                Appointment.hospital_id == hospital_id,
                Appointment.status == "completed",
            )
        )
    ).scalar() or 0

    active_patients = (
        await db.execute(
            select(func.count(func.distinct(Appointment.patient_id))).where(
                Appointment.hospital_id == hospital_id
            )
        )
    ).scalar() or 0

    total_patients = (
        await db.execute(select(func.count()).select_from(PatientProfile))
    ).scalar() or 0

    pending_prescriptions = (
        await db.execute(
            select(func.count()).select_from(Prescription).where(
                Prescription.hospital_id == hospital_id,
                Prescription.is_verified == False,  # noqa: E712
            )
        )
    ).scalar() or 0

    total_doctors = (
        await db.execute(
            select(func.count()).select_from(Doctor).where(Doctor.hospital_id == hospital_id)
        )
    ).scalar() or 0

    active_doctors = (
        await db.execute(
            select(func.count()).select_from(Doctor).where(
                Doctor.hospital_id == hospital_id,
                Doctor.is_active == True,  # noqa: E712
            )
        )
    ).scalar() or 0

    doctors_available = (
        await db.execute(
            select(func.count()).select_from(Doctor).where(
                Doctor.hospital_id == hospital_id,
                Doctor.is_active == True,  # noqa: E712
                Doctor.is_available == True,  # noqa: E712
            )
        )
    ).scalar() or 0

    total_claims = (
        await db.execute(
            select(func.count()).select_from(Claim).where(Claim.hospital_id == hospital_id)
        )
    ).scalar() or 0

    pending_claims = (
        await db.execute(
            select(func.count()).select_from(Claim).where(
                Claim.hospital_id == hospital_id,
                Claim.actual_status.in_(["pending", "under_review", "additional_info_required"]),
            )
        )
    ).scalar() or 0

    return HospitalDashboardStats(
        total_patients=active_patients or total_patients,
        total_doctors=total_doctors,
        active_doctors=active_doctors,
        doctors_available=doctors_available,
        active_patients=active_patients,
        today_appointments=today_appointments,
        pending_appointments=pending_appointments,
        completed_appointments=completed_appointments,
        pending_prescriptions=pending_prescriptions,
        pending_insurance_claims=pending_claims,
        total_insurance_claims=total_claims,
    )


@router.get("/api/hospital/dashboard/weekly-appointments", response_model=List[WeeklyAppointmentData])
async def weekly_appointments(
    current_user=Depends(require_role("hospital_staff", "doctor")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    week_start = (now - timedelta(days=6)).replace(hour=0, minute=0, second=0, microsecond=0)

    result = await db.execute(
        select(Appointment).where(
            Appointment.hospital_id == ctx.hospital_id,
            Appointment.scheduled_at >= week_start,
        )
    )
    appointments = result.scalars().all()

    days_map: dict[str, int] = {}
    for i in range(7):
        day = week_start + timedelta(days=i)
        days_map[day.strftime("%a")] = 0

    for appt in appointments:
        if appt.scheduled_at:
            dt = appt.scheduled_at
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            label = dt.strftime("%a")
            if label in days_map:
                days_map[label] += 1

    return [WeeklyAppointmentData(day=day, count=count) for day, count in days_map.items()]


@router.get("/api/hospital/dashboard/monthly-trends", response_model=List[MonthlyTrendData])
async def monthly_trends(
    current_user=Depends(require_role("hospital_staff", "doctor")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    appts = (
        await db.execute(
            select(Appointment).where(Appointment.hospital_id == ctx.hospital_id)
        )
    ).scalars().all()

    now = datetime.now(timezone.utc)
    buckets: dict[str, dict] = {}
    for offset in range(5, -1, -1):
        m_dt = (now.replace(day=1) - timedelta(days=offset * 28)).replace(day=1)
        key = m_dt.strftime("%b %Y")
        buckets[key] = {"appointments": 0, "patients": set()}

    for a in appts:
        dt = a.scheduled_at or a.created_at
        if dt:
            key = dt.strftime("%b %Y")
            if key in buckets:
                buckets[key]["appointments"] += 1
                buckets[key]["patients"].add(a.patient_id)

    return [
        MonthlyTrendData(
            month=k.split(" ")[0],
            appointments=v["appointments"],
            patients=len(v["patients"]),
        )
        for k, v in buckets.items()
    ]


@router.get("/api/hospital/doctors", response_model=List[DoctorOut])
async def list_hospital_doctors(
    search: Optional[str] = Query(None),
    specialisation: Optional[str] = Query(None),
    current_user=Depends(require_role("hospital_staff", "doctor")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    return await doctor_service.list_doctors_for_hospital(
        db, ctx.hospital_id, search=search, specialisation=specialisation
    )


@router.get("/api/hospital/claims", response_model=List[ClaimOut])
async def list_hospital_claims(
    current_user=Depends(require_role("hospital_staff", "doctor")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    return await insurance_service.list_claims_for_hospital(db, ctx.hospital_id)


@router.post("/api/hospital/claims", response_model=ClaimOut, status_code=201)
async def create_hospital_claim(
    data: ClaimCreate,
    current_user=Depends(require_role("hospital_staff", "doctor")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    if not data.patient_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="patient_id is required")
    has_rel = await patient_service.has_care_relationship(db, data.patient_id, ctx.hospital_id)
    if not has_rel:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No care relationship with this patient at your hospital",
        )
    return await insurance_service.submit_claim(
        db,
        patient_id=data.patient_id,
        data=data,
        submitted_by=current_user.id,
        actor_role=current_user.role,
        hospital_id=ctx.hospital_id,
    )


@router.get("/api/hospital/patients/{patient_id}/policies", response_model=List[PatientInsuranceOut])
async def get_hospital_patient_policies(
    patient_id: str,
    current_user=Depends(require_role("hospital_staff", "doctor")),
    ctx: HospitalContext = Depends(require_hospital_context),
    db: AsyncSession = Depends(get_db),
):
    has_rel = await patient_service.has_care_relationship(db, patient_id, ctx.hospital_id)
    if not has_rel:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No care relationship with this patient at your hospital",
        )
    return await insurance_service.get_my_policies(db, patient_id)


@router.get("/api/insurance/companies")
async def list_insurance_companies(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    res = await db.execute(select(InsuranceCompany).where(InsuranceCompany.is_active == True))  # noqa: E712
    return [
        {"id": str(c.id), "name": c.name, "contact_email": c.contact_email, "contact_phone": c.contact_phone}
        for c in res.scalars().all()
    ]
