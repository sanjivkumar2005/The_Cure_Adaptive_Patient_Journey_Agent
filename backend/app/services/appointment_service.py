from typing import List, Optional
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.appointment import Appointment
from app.schemas.appointment import AppointmentCreate, AppointmentStatusUpdate


async def create(db: AsyncSession, patient_id: str, data: AppointmentCreate) -> Appointment:
    appt = Appointment(
        patient_id=patient_id,
        doctor_id=data.doctor_id,
        hospital_id=data.hospital_id,
        scheduled_at=data.scheduled_at,
        reason=data.reason,
        status="pending",
    )
    db.add(appt)
    await db.commit()
    await db.refresh(appt)
    return appt


async def list_for_patient(db: AsyncSession, patient_id: str) -> List[Appointment]:
    result = await db.execute(
        select(Appointment)
        .where(Appointment.patient_id == patient_id)
        .order_by(Appointment.created_at.desc())
    )
    return result.scalars().all()


async def list_for_doctor(db: AsyncSession, doctor_id: str) -> List[Appointment]:
    result = await db.execute(
        select(Appointment)
        .where(Appointment.doctor_id == doctor_id)
        .order_by(Appointment.scheduled_at.asc())
    )
    return result.scalars().all()


async def list_for_hospital(
    db: AsyncSession,
    hospital_id: str,
    status: Optional[str] = None,
    patient_id: Optional[str] = None,
    limit: Optional[int] = None,
    sort: Optional[str] = None,
) -> List[Appointment]:
    """Appointments at the given hospital with optional filters."""
    q = select(Appointment).where(Appointment.hospital_id == hospital_id)
    if status:
        q = q.where(Appointment.status == status)
    if patient_id:
        q = q.where(Appointment.patient_id == patient_id)
    if sort == "desc":
        q = q.order_by(Appointment.created_at.desc())
    else:
        q = q.order_by(Appointment.scheduled_at.asc())
    if limit:
        q = q.limit(limit)
    result = await db.execute(q)
    return result.scalars().all()


async def list_for_doctor_filtered(
    db: AsyncSession,
    doctor_user_id: str,
    status: Optional[str] = None,
    patient_id: Optional[str] = None,
    limit: Optional[int] = None,
    sort: Optional[str] = None,
) -> List[Appointment]:
    """Appointments assigned to the given doctor (users.id) with optional filters."""
    q = select(Appointment).where(Appointment.doctor_id == doctor_user_id)
    if status:
        q = q.where(Appointment.status == status)
    if patient_id:
        q = q.where(Appointment.patient_id == patient_id)
    if sort == "desc":
        q = q.order_by(Appointment.created_at.desc())
    else:
        q = q.order_by(Appointment.scheduled_at.asc())
    if limit:
        q = q.limit(limit)
    result = await db.execute(q)
    return result.scalars().all()


async def list_all(
    db: AsyncSession,
    status: Optional[str] = None,
    patient_id: Optional[str] = None,
    limit: Optional[int] = None,
    sort: Optional[str] = None,
) -> List[Appointment]:
    q = select(Appointment)
    if status:
        q = q.where(Appointment.status == status)
    if patient_id:
        q = q.where(Appointment.patient_id == patient_id)
    if sort == "desc":
        q = q.order_by(Appointment.created_at.desc())
    else:
        q = q.order_by(Appointment.scheduled_at.asc())
    if limit:
        q = q.limit(limit)
    result = await db.execute(q)
    return result.scalars().all()


async def get_by_id(db: AsyncSession, appointment_id: str) -> Appointment:
    result = await db.execute(
        select(Appointment).where(Appointment.id == appointment_id)
    )
    appt = result.scalar_one_or_none()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    return appt


async def update_status(
    db: AsyncSession, appointment_id: str, data: AppointmentStatusUpdate
) -> Appointment:
    result = await db.execute(
        select(Appointment).where(Appointment.id == appointment_id)
    )
    appt = result.scalar_one_or_none()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    appt.status = data.status
    if data.notes:
        appt.notes = data.notes
    await db.commit()
    await db.refresh(appt)
    return appt


async def cancel(db: AsyncSession, appointment_id: str, requesting_user_id: str) -> None:
    result = await db.execute(
        select(Appointment).where(Appointment.id == appointment_id)
    )
    appt = result.scalar_one_or_none()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    if appt.patient_id != requesting_user_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot cancel another patient's appointment")
    appt.status = "cancelled"
    await db.commit()
