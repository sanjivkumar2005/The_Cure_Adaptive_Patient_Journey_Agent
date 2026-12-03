from typing import List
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


async def list_for_hospital(db: AsyncSession, hospital_id: str) -> List[Appointment]:
    result = await db.execute(
        select(Appointment)
        .where(Appointment.hospital_id == hospital_id)
        .order_by(Appointment.scheduled_at.asc())
    )
    return result.scalars().all()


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
