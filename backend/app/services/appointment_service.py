from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import HTTPException, status

from app.models.appointment import Appointment
from app.models.hospital import Doctor, Hospital, HospitalStaff
from app.models.users import PatientProfile
from app.schemas.appointment import AppointmentCreate, AppointmentOut, AppointmentStatusUpdate
from app.services import notification_service


async def _enrich_appointments(db: AsyncSession, items: List[Appointment]) -> List[AppointmentOut]:
    if not items:
        return []

    patient_ids = {a.patient_id for a in items if a.patient_id}
    doctor_user_ids = {a.doctor_id for a in items if a.doctor_id}
    hospital_ids = {a.hospital_id for a in items if a.hospital_id}

    pat_map = {}
    if patient_ids:
        res = await db.execute(select(PatientProfile).where(PatientProfile.user_id.in_(patient_ids)))
        for p in res.scalars().all():
            pat_map[p.user_id] = p

    doc_map = {}
    if doctor_user_ids:
        res = await db.execute(select(Doctor).where(Doctor.user_id.in_(doctor_user_ids)))
        for d in res.scalars().all():
            doc_map[d.user_id] = d

    hosp_map = {}
    if hospital_ids:
        res = await db.execute(select(Hospital).where(Hospital.id.in_(hospital_ids)))
        for h in res.scalars().all():
            hosp_map[h.id] = h

    out: List[AppointmentOut] = []
    for a in items:
        p = pat_map.get(a.patient_id)
        d = doc_map.get(a.doctor_id)
        h = hosp_map.get(a.hospital_id)
        out.append(
            AppointmentOut(
                id=str(a.id),
                patient_id=str(a.patient_id),
                doctor_id=str(a.doctor_id) if a.doctor_id else None,
                hospital_id=str(a.hospital_id) if a.hospital_id else None,
                scheduled_at=a.scheduled_at,
                status=a.status,
                reason=a.reason,
                notes=a.notes,
                rejection_reason=a.rejection_reason,
                consultation_summary=a.consultation_summary,
                appointment_type=a.appointment_type,
                created_at=a.created_at,
                patient_name=p.full_name if p else None,
                patient_number=p.patient_number if p else None,
                doctor_name=d.full_name if d else None,
                doctor_specialisation=d.specialisation if d else None,
                hospital_name=h.name if h else None,
            )
        )
    return out


async def create(db: AsyncSession, patient_id, data: AppointmentCreate) -> AppointmentOut:
    doctor_user_id = data.doctor_id
    hospital_id = data.hospital_id

    if data.doctor_id:
        # Accept either Doctor.user_id or Doctor.id seamlessly
        doc_res = await db.execute(
            select(Doctor).where(
                (Doctor.user_id == data.doctor_id) | (Doctor.id == data.doctor_id)
            )
        )
        doctor = doc_res.scalar_one_or_none()
        if not doctor:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Selected doctor not found",
            )
        if not doctor.is_active or not doctor.is_available:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected doctor is currently unavailable for booking",
            )
        doctor_user_id = doctor.user_id
        if not hospital_id:
            hospital_id = doctor.hospital_id

        # Prevent double-booking the same doctor & time slot
        if data.scheduled_at:
            conflict = await db.execute(
                select(Appointment.id).where(
                    Appointment.doctor_id == doctor_user_id,
                    Appointment.scheduled_at == data.scheduled_at,
                    Appointment.status.in_(["pending", "confirmed"]),
                )
            )
            if conflict.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Appointment slot is unavailable. Please select another time.",
                )

    appt = Appointment(
        patient_id=patient_id,
        doctor_id=doctor_user_id,
        hospital_id=hospital_id,
        scheduled_at=data.scheduled_at,
        reason=data.reason,
        appointment_type=data.appointment_type or "in_person",
        status="pending",
    )
    db.add(appt)
    await db.commit()
    await db.refresh(appt)

    # Notify hospital staff + patient
    try:
        await notification_service.create_notification(
            db,
            user_id=patient_id,
            title="Appointment Requested",
            message="Your appointment request has been submitted and is awaiting hospital confirmation.",
            notif_type="appointment",
            related_entity_type="appointment",
            related_entity_id=appt.id,
        )
        if hospital_id:
            staff_res = await db.execute(
                select(HospitalStaff.user_id).where(HospitalStaff.hospital_id == hospital_id)
            )
            for (staff_uid,) in staff_res.all():
                await notification_service.create_notification(
                    db,
                    user_id=staff_uid,
                    title="New Appointment Request",
                    message=f"A patient requested an appointment ({data.reason or 'Consultation'}).",
                    notif_type="appointment",
                    related_entity_type="appointment",
                    related_entity_id=appt.id,
                )
    except Exception:
        pass

    return (await _enrich_appointments(db, [appt]))[0]


async def list_for_patient(db: AsyncSession, patient_id) -> List[AppointmentOut]:
    result = await db.execute(
        select(Appointment)
        .where(Appointment.patient_id == patient_id)
        .order_by(Appointment.created_at.desc())
    )
    return await _enrich_appointments(db, result.scalars().all())


async def list_for_doctor(db: AsyncSession, doctor_id) -> List[AppointmentOut]:
    result = await db.execute(
        select(Appointment)
        .where(Appointment.doctor_id == doctor_id)
        .order_by(Appointment.scheduled_at.asc())
    )
    return await _enrich_appointments(db, result.scalars().all())


async def list_for_hospital(
    db: AsyncSession,
    hospital_id,
    status: Optional[str] = None,
    patient_id: Optional[str] = None,
    limit: Optional[int] = None,
    sort: Optional[str] = None,
) -> List[AppointmentOut]:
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
    return await _enrich_appointments(db, result.scalars().all())


async def list_for_doctor_filtered(
    db: AsyncSession,
    doctor_user_id,
    status: Optional[str] = None,
    patient_id: Optional[str] = None,
    limit: Optional[int] = None,
    sort: Optional[str] = None,
) -> List[AppointmentOut]:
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
    return await _enrich_appointments(db, result.scalars().all())


async def get_raw_by_id(db: AsyncSession, appointment_id: str) -> Appointment:
    result = await db.execute(
        select(Appointment).where(Appointment.id == appointment_id)
    )
    appt = result.scalar_one_or_none()
    if not appt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
    return appt


async def get_by_id(db: AsyncSession, appointment_id: str) -> AppointmentOut:
    appt = await get_raw_by_id(db, appointment_id)
    return (await _enrich_appointments(db, [appt]))[0]


async def update_status(
    db: AsyncSession, appointment_id: str, data: AppointmentStatusUpdate
) -> AppointmentOut:
    appt = await get_raw_by_id(db, appointment_id)
    appt.status = data.status
    if data.notes is not None:
        appt.notes = data.notes
    if data.rejection_reason is not None:
        appt.rejection_reason = data.rejection_reason
    if data.consultation_summary is not None:
        appt.consultation_summary = data.consultation_summary
    await db.commit()
    await db.refresh(appt)

    try:
        status_label = {
            "confirmed": "accepted and confirmed",
            "rejected": "declined by the hospital",
            "completed": "marked as completed",
            "cancelled": "cancelled",
        }.get(data.status, f"updated to {data.status}")
        await notification_service.create_notification(
            db,
            user_id=appt.patient_id,
            title=f"Appointment {data.status.title()}",
            message=f"Your appointment has been {status_label}."
            + (f" Note: {data.rejection_reason or data.notes}" if (data.rejection_reason or data.notes) else ""),
            notif_type="appointment",
            related_entity_type="appointment",
            related_entity_id=appt.id,
        )
    except Exception:
        pass

    return (await _enrich_appointments(db, [appt]))[0]


async def cancel(db: AsyncSession, appointment_id: str, requesting_user_id) -> None:
    appt = await get_raw_by_id(db, appointment_id)
    if str(appt.patient_id) != str(requesting_user_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot cancel another patient's appointment")
    appt.status = "cancelled"
    await db.commit()
    if appt.hospital_id:
        try:
            staff_res = await db.execute(
                select(HospitalStaff.user_id).where(HospitalStaff.hospital_id == appt.hospital_id)
            )
            for (staff_uid,) in staff_res.all():
                await notification_service.create_notification(
                    db,
                    user_id=staff_uid,
                    title="Appointment Cancelled",
                    message="A patient cancelled their upcoming appointment.",
                    notif_type="appointment",
                    related_entity_type="appointment",
                    related_entity_id=appt.id,
                )
        except Exception:
            pass
