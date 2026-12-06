"""Service layer for doctor directory, availability, and doctor-account management."""

from datetime import date, datetime, time, timedelta, timezone
from typing import List, Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.appointment import Appointment
from app.models.hospital import Doctor, DoctorAvailability, Hospital
from app.models.users import User
from app.schemas.doctor import DoctorAvailabilitySlotIn, DoctorCreate, DoctorOut, DoctorUpdate
from app.security.hashing import hash_password


def _doctor_to_out(d: Doctor, h: Optional[Hospital] = None) -> DoctorOut:
    return DoctorOut(
        id=str(d.id),
        user_id=str(d.user_id),
        hospital_id=str(d.hospital_id) if d.hospital_id else None,
        hospital_name=h.name if h else None,
        hospital_city=h.city if h else None,
        full_name=d.full_name or "Doctor",
        specialisation=d.specialisation,
        department=d.department or d.specialisation,
        license_number=d.license_number,
        qualification=d.qualification,
        experience_years=d.experience_years or 0,
        consultation_fee=float(d.consultation_fee) if d.consultation_fee is not None else None,
        phone=d.phone,
        email=d.email,
        bio=d.bio,
        avatar_url=d.avatar_url,
        availability_schedule=d.availability_schedule or {},
        is_available=bool(d.is_available),
        is_active=bool(d.is_active),
        created_at=d.created_at,
    )


async def list_doctors_for_hospital(
    db: AsyncSession,
    hospital_id,
    search: Optional[str] = None,
    specialisation: Optional[str] = None,
    active_only: Optional[bool] = None,
) -> List[DoctorOut]:
    q = (
        select(Doctor, Hospital)
        .join(Hospital, Hospital.id == Doctor.hospital_id, isouter=True)
        .where(Doctor.hospital_id == hospital_id)
    )
    if active_only is True:
        q = q.where(Doctor.is_active == True)  # noqa: E712
    elif active_only is False:
        q = q.where(Doctor.is_active == False)  # noqa: E712
    if specialisation:
        q = q.where(Doctor.specialisation.ilike(f"%{specialisation}%"))
    if search:
        q = q.where(
            or_(
                Doctor.full_name.ilike(f"%{search}%"),
                Doctor.specialisation.ilike(f"%{search}%"),
                Doctor.qualification.ilike(f"%{search}%"),
            )
        )
    result = await db.execute(q.order_by(Doctor.is_active.desc(), Doctor.full_name))
    return [_doctor_to_out(d, h) for d, h in result.all()]


async def list_all_doctors(
    db: AsyncSession,
    search: Optional[str] = None,
    specialisation: Optional[str] = None,
    hospital_id: Optional[str] = None,
    city: Optional[str] = None,
    active_only: bool = True,
) -> List[DoctorOut]:
    q = select(Doctor, Hospital).join(Hospital, Hospital.id == Doctor.hospital_id, isouter=True)
    if active_only:
        q = q.where(Doctor.is_active == True, Doctor.is_available == True)  # noqa: E712
    if hospital_id:
        q = q.where(Doctor.hospital_id == hospital_id)
    if specialisation:
        q = q.where(Doctor.specialisation.ilike(f"%{specialisation}%"))
    if city:
        q = q.where(Hospital.city.ilike(f"%{city}%"))
    if search:
        q = q.where(
            or_(
                Doctor.full_name.ilike(f"%{search}%"),
                Doctor.specialisation.ilike(f"%{search}%"),
                Hospital.name.ilike(f"%{search}%"),
                Hospital.city.ilike(f"%{search}%"),
            )
        )
    result = await db.execute(q.order_by(Doctor.full_name))
    return [_doctor_to_out(d, h) for d, h in result.all()]


async def create_doctor(
    db: AsyncSession, hospital_id, data: DoctorCreate
) -> DoctorOut:
    clean_email = data.email.lower().strip()
    existing = await db.execute(select(User).where(User.email == clean_email))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user = User(
        email=clean_email,
        password_hash=hash_password(data.password),
        role="doctor",
        is_active=data.is_active,
    )
    db.add(user)
    await db.flush()

    full_name = (data.full_name or "").strip() or clean_email.split("@")[0].replace(".", " ").title()
    if not full_name.lower().startswith("dr"):
        full_name = f"Dr. {full_name}"

    lic = data.license_number or f"LIC-{str(uuid.uuid4())[:8].upper()}"
    sched = data.availability_schedule or {
        "days": ["Mon", "Tue", "Wed", "Thu", "Fri"],
        "start": "09:00",
        "end": "17:00",
        "slot_minutes": 30,
    }

    doctor = Doctor(
        user_id=user.id,
        hospital_id=hospital_id,
        full_name=full_name,
        specialisation=data.specialisation or "General Medicine",
        department=data.department or data.specialisation or "General Medicine",
        license_number=lic,
        qualification=data.qualification or "MBBS, MD",
        experience_years=data.experience_years,
        consultation_fee=data.consultation_fee,
        phone=data.phone,
        email=clean_email,
        bio=data.bio,
        availability_schedule=sched,
        is_available=data.is_available,
        is_active=data.is_active,
    )
    db.add(doctor)
    await db.flush()

    # Seed default Mon-Fri availability rows
    for dow in range(0, 5):
        db.add(
            DoctorAvailability(
                doctor_id=doctor.id,
                day_of_week=dow,
                start_time="09:00",
                end_time="13:00",
                slot_duration_minutes=30,
                is_active=True,
            )
        )
        db.add(
            DoctorAvailability(
                doctor_id=doctor.id,
                day_of_week=dow,
                start_time="14:00",
                end_time="17:00",
                slot_duration_minutes=30,
                is_active=True,
            )
        )

    await db.commit()
    await db.refresh(doctor)
    h = (await db.execute(select(Hospital).where(Hospital.id == hospital_id))).scalar_one_or_none()
    return _doctor_to_out(doctor, h)


async def get_doctor_by_id(db: AsyncSession, doctor_id: str) -> Optional[Doctor]:
    result = await db.execute(select(Doctor).where(Doctor.id == doctor_id))
    return result.scalar_one_or_none()


async def get_doctor_detail(db: AsyncSession, doctor_id: str) -> DoctorOut:
    result = await db.execute(
        select(Doctor, Hospital)
        .join(Hospital, Hospital.id == Doctor.hospital_id, isouter=True)
        .where(Doctor.id == doctor_id)
    )
    row = result.first()
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")
    return _doctor_to_out(row[0], row[1])


async def update_doctor(
    db: AsyncSession, doctor_id: str, hospital_id, data: DoctorUpdate
) -> DoctorOut:
    doctor = await get_doctor_by_id(db, doctor_id)
    if not doctor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")
    if str(doctor.hospital_id) != str(hospital_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Doctor belongs to another hospital",
        )

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(doctor, field, value)

    if data.is_active is not None:
        user_res = await db.execute(select(User).where(User.id == doctor.user_id))
        u = user_res.scalar_one_or_none()
        if u:
            u.is_active = data.is_active
        if not data.is_active:
            doctor.is_available = False

    await db.commit()
    await db.refresh(doctor)
    h = (await db.execute(select(Hospital).where(Hospital.id == doctor.hospital_id))).scalar_one_or_none()
    return _doctor_to_out(doctor, h)


async def set_doctor_status(
    db: AsyncSession, doctor_id: str, hospital_id, is_active: bool
) -> DoctorOut:
    return await update_doctor(
        db,
        doctor_id,
        hospital_id,
        DoctorUpdate(is_active=is_active, is_available=is_active),
    )


async def get_doctor_availability(db: AsyncSession, doctor_id: str) -> List[DoctorAvailability]:
    res = await db.execute(
        select(DoctorAvailability)
        .where(DoctorAvailability.doctor_id == doctor_id)
        .order_by(DoctorAvailability.day_of_week, DoctorAvailability.start_time)
    )
    return res.scalars().all()


async def replace_doctor_availability(
    db: AsyncSession,
    doctor_id: str,
    hospital_id,
    slots: List[DoctorAvailabilitySlotIn],
) -> List[DoctorAvailability]:
    doctor = await get_doctor_by_id(db, doctor_id)
    if not doctor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doctor not found")
    if str(doctor.hospital_id) != str(hospital_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Doctor belongs to another hospital")

    existing = await get_doctor_availability(db, doctor_id)
    for row in existing:
        await db.delete(row)
    await db.flush()

    created = []
    for s in slots:
        item = DoctorAvailability(
            doctor_id=doctor.id,
            day_of_week=s.day_of_week,
            start_time=s.start_time,
            end_time=s.end_time,
            slot_duration_minutes=s.slot_duration_minutes,
            is_active=s.is_active,
        )
        db.add(item)
        created.append(item)
    await db.commit()
    for item in created:
        await db.refresh(item)
    return created


async def get_bookable_slots(db: AsyncSession, doctor_id: str, target_date: date) -> List[dict]:
    """Compute free 30-min (or configured) time slots for a doctor on target_date."""
    doctor = await get_doctor_by_id(db, doctor_id)
    if not doctor or not doctor.is_active or not doctor.is_available:
        return []

    dow = target_date.weekday()  # 0=Mon..6=Sun
    av_res = await db.execute(
        select(DoctorAvailability).where(
            DoctorAvailability.doctor_id == doctor.id,
            DoctorAvailability.day_of_week == dow,
            DoctorAvailability.is_active == True,  # noqa: E712
        )
    )
    windows = av_res.scalars().all()

    # Fallback default weekday schedule if no explicit rows configured
    if not windows and dow < 6:
        windows = [
            DoctorAvailability(
                doctor_id=doctor.id,
                day_of_week=dow,
                start_time="09:00",
                end_time="13:00",
                slot_duration_minutes=30,
                is_active=True,
            ),
            DoctorAvailability(
                doctor_id=doctor.id,
                day_of_week=dow,
                start_time="14:00",
                end_time="17:00",
                slot_duration_minutes=30,
                is_active=True,
            ),
        ]

    day_start = datetime.combine(target_date, time.min, tzinfo=timezone.utc)
    day_end = day_start + timedelta(days=1)

    booked_res = await db.execute(
        select(Appointment.scheduled_at).where(
            Appointment.doctor_id == doctor.user_id,
            Appointment.scheduled_at >= day_start,
            Appointment.scheduled_at < day_end,
            Appointment.status.in_(["pending", "confirmed"]),
        )
    )
    booked_hm = set()
    for (dt,) in booked_res.all():
        if dt:
            booked_hm.add(dt.strftime("%H:%M"))

    now = datetime.now(timezone.utc)
    slots: List[dict] = []
    for w in windows:
        sh, sm = [int(x) for x in w.start_time.split(":")]
        eh, em = [int(x) for x in w.end_time.split(":")]
        cur = datetime.combine(target_date, time(sh, sm), tzinfo=timezone.utc)
        end_dt = datetime.combine(target_date, time(eh, em), tzinfo=timezone.utc)
        step = timedelta(minutes=w.slot_duration_minutes or 30)
        while cur + step <= end_dt:
            hm = cur.strftime("%H:%M")
            is_past = target_date == now.date() and cur <= now
            slots.append({
                "time": hm,
                "iso": cur.isoformat(),
                "available": (hm not in booked_hm) and not is_past,
            })
            cur += step
    return slots
