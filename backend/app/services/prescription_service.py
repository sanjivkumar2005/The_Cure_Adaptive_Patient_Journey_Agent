from datetime import date, datetime, timedelta, timezone
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.hospital import Doctor, Hospital
from app.models.medication import MedicationSchedule
from app.models.prescription import Prescription, PrescriptionMedicine
from app.models.users import PatientProfile
from app.schemas.prescription import PrescriptionCreate, PrescriptionMedicineIn, PrescriptionOut
from app.services import notification_service


def _parse_schedule_times(frequency: Optional[str]) -> tuple[bool, bool, bool, list[str]]:
    f = (frequency or "").lower()
    morning = any(k in f for k in ("once", "morning", "twice", "three", "thrice", "1-0-1", "1-1-1", "bd", "tds", "od"))
    afternoon = any(k in f for k in ("three", "thrice", "afternoon", "1-1-1", "tds", "four", "qid"))
    night = any(k in f for k in ("twice", "three", "thrice", "night", "bedtime", "evening", "1-0-1", "1-1-1", "0-0-1", "hs", "bd", "tds"))
    if not (morning or afternoon or night):
        morning = True
    times = []
    if morning:
        times.append("08:00")
    if afternoon:
        times.append("13:00")
    if night:
        times.append("21:00")
    return morning, afternoon, night, times


def _parse_duration_days(duration: Optional[str]) -> int:
    if not duration:
        return 7
    import re
    m = re.search(r"(\d+)", str(duration))
    if not m:
        return 7
    val = int(m.group(1))
    if "week" in duration.lower():
        return val * 7
    if "month" in duration.lower():
        return val * 30
    return max(1, min(val, 365))


async def _enrich_prescriptions(db: AsyncSession, items: List[Prescription]) -> List[PrescriptionOut]:
    if not items:
        return []
    rx_ids = [r.id for r in items]
    pat_ids = {r.patient_id for r in items if r.patient_id}
    doc_ids = {r.doctor_id for r in items if r.doctor_id}
    hosp_ids = {r.hospital_id for r in items if r.hospital_id}

    meds_map: dict = {}
    meds_res = await db.execute(
        select(PrescriptionMedicine).where(PrescriptionMedicine.prescription_id.in_(rx_ids))
    )
    for m in meds_res.scalars().all():
        meds_map.setdefault(m.prescription_id, []).append(
            PrescriptionMedicineIn(
                medicine_name=m.medicine_name,
                dosage=m.dosage,
                frequency=m.frequency,
                duration=m.duration,
                instructions=m.instructions,
            )
        )

    pat_map = {}
    if pat_ids:
        res = await db.execute(select(PatientProfile).where(PatientProfile.user_id.in_(pat_ids)))
        for p in res.scalars().all():
            pat_map[p.user_id] = p.full_name

    doc_map = {}
    if doc_ids:
        res = await db.execute(select(Doctor).where(Doctor.user_id.in_(doc_ids)))
        for d in res.scalars().all():
            doc_map[d.user_id] = d.full_name

    hosp_map = {}
    if hosp_ids:
        res = await db.execute(select(Hospital).where(Hospital.id.in_(hosp_ids)))
        for h in res.scalars().all():
            hosp_map[h.id] = h.name

    out: List[PrescriptionOut] = []
    for r in items:
        med_list = meds_map.get(r.id, [])
        if not med_list and isinstance(r.structured_data, dict):
            for raw_m in r.structured_data.get("medications", []) or []:
                if isinstance(raw_m, dict) and raw_m.get("name"):
                    med_list.append(
                        PrescriptionMedicineIn(
                            medicine_name=str(raw_m.get("name")),
                            dosage=raw_m.get("dosage"),
                            frequency=raw_m.get("frequency"),
                            duration=raw_m.get("duration"),
                            instructions=raw_m.get("instructions"),
                        )
                    )
        out.append(
            PrescriptionOut(
                id=str(r.id),
                appointment_id=str(r.appointment_id) if r.appointment_id else None,
                doctor_id=str(r.doctor_id) if r.doctor_id else None,
                hospital_id=str(r.hospital_id) if r.hospital_id else None,
                patient_id=str(r.patient_id),
                patient_name=pat_map.get(r.patient_id),
                doctor_name=r.doctor_name or doc_map.get(r.doctor_id) or (
                    r.structured_data.get("doctor_name") if isinstance(r.structured_data, dict) else None
                ),
                hospital_name=hosp_map.get(r.hospital_id),
                prescription_date=r.prescription_date,
                diagnosis=r.diagnosis,
                notes=r.notes,
                raw_ocr_text=r.raw_ocr_text,
                structured_data=r.structured_data,
                confidence_score=float(r.confidence_score) if r.confidence_score is not None else None,
                is_verified=r.is_verified,
                verified_at=r.verified_at,
                file_path=r.file_path,
                file_url=r.file_url,
                file_name=r.file_name,
                medicines=med_list,
                created_at=r.created_at,
            )
        )
    return out


async def create_prescription(
    db: AsyncSession,
    actor_user_id,
    data: PrescriptionCreate,
    doctor_user_id=None,
    hospital_id=None,
    is_verified: bool = False,
) -> PrescriptionOut:
    target_patient_id = data.patient_id or actor_user_id

    structured = data.structured_data if isinstance(data.structured_data, dict) else {}
    meds_to_save: List[PrescriptionMedicineIn] = list(data.medicines or [])
    if not meds_to_save and isinstance(structured.get("medications"), list):
        for raw_m in structured["medications"]:
            if isinstance(raw_m, dict) and (raw_m.get("name") or raw_m.get("medicine_name")):
                meds_to_save.append(
                    PrescriptionMedicineIn(
                        medicine_name=str(raw_m.get("medicine_name") or raw_m.get("name")),
                        dosage=raw_m.get("dosage"),
                        frequency=raw_m.get("frequency"),
                        duration=raw_m.get("duration"),
                        instructions=raw_m.get("instructions"),
                    )
                )

    # Keep structured_data synchronized with medicines list
    if meds_to_save:
        structured = {
            **structured,
            "medications": [
                {
                    "name": m.medicine_name,
                    "dosage": m.dosage or "",
                    "frequency": m.frequency or "",
                    "duration": m.duration,
                    "instructions": m.instructions,
                }
                for m in meds_to_save
            ],
        }

    rx = Prescription(
        appointment_id=data.appointment_id,
        doctor_id=doctor_user_id,
        hospital_id=hospital_id or data.hospital_id,
        patient_id=target_patient_id,
        prescription_date=data.prescription_date or date.today(),
        diagnosis=data.diagnosis or structured.get("diagnosis"),
        notes=data.notes or structured.get("notes"),
        raw_ocr_text=data.raw_ocr_text,
        structured_data=structured or None,
        confidence_score=data.confidence_score,
        is_verified=is_verified,
        verified_at=datetime.now(timezone.utc) if is_verified else None,
        verified_by=actor_user_id if is_verified else None,
        file_path=data.file_path,
        file_url=data.file_url,
        file_name=data.file_name,
        doctor_name=data.doctor_name or structured.get("doctor_name"),
        uploaded_by=actor_user_id,
    )
    db.add(rx)
    await db.flush()

    for m in meds_to_save:
        db.add(
            PrescriptionMedicine(
                prescription_id=rx.id,
                medicine_name=m.medicine_name,
                dosage=m.dosage,
                frequency=m.frequency,
                duration=m.duration,
                instructions=m.instructions,
            )
        )
        if data.auto_create_schedule:
            morning, afternoon, night, times = _parse_schedule_times(m.frequency)
            days = _parse_duration_days(m.duration)
            start_d = data.prescription_date or date.today()
            db.add(
                MedicationSchedule(
                    prescription_id=rx.id,
                    patient_id=target_patient_id,
                    medicine_name=m.medicine_name,
                    dosage=m.dosage,
                    frequency=m.frequency or "once daily",
                    scheduled_times=times,
                    start_date=start_d,
                    end_date=start_d + timedelta(days=days),
                    is_active=True,
                    instructions=m.instructions,
                    morning=morning,
                    afternoon=afternoon,
                    night=night,
                )
            )

    await db.commit()
    await db.refresh(rx)

    try:
        await notification_service.create_notification(
            db,
            user_id=target_patient_id,
            title="Prescription Added",
            message=f"Prescription with {len(meds_to_save)} medicine(s) has been saved to your records.",
            notif_type="prescription",
            related_entity_type="prescription",
            related_entity_id=rx.id,
        )
    except Exception:
        pass

    return (await _enrich_prescriptions(db, [rx]))[0]


async def verify_prescription(db: AsyncSession, prescription_id: str, verifier_id=None) -> PrescriptionOut:
    result = await db.execute(
        select(Prescription).where(Prescription.id == prescription_id)
    )
    rx = result.scalar_one_or_none()
    if not rx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found")
    rx.is_verified = True
    rx.verified_at = datetime.now(timezone.utc)
    if verifier_id:
        rx.verified_by = verifier_id
    await db.commit()
    await db.refresh(rx)
    return (await _enrich_prescriptions(db, [rx]))[0]


async def list_by_patient(db: AsyncSession, patient_id) -> List[PrescriptionOut]:
    result = await db.execute(
        select(Prescription)
        .where(Prescription.patient_id == patient_id)
        .order_by(Prescription.created_at.desc())
    )
    return await _enrich_prescriptions(db, result.scalars().all())


async def list_by_hospital(db: AsyncSession, hospital_id) -> List[PrescriptionOut]:
    result = await db.execute(
        select(Prescription)
        .where(Prescription.hospital_id == hospital_id)
        .order_by(Prescription.created_at.desc())
    )
    return await _enrich_prescriptions(db, result.scalars().all())


async def get_raw_by_id(db: AsyncSession, prescription_id: str) -> Prescription:
    result = await db.execute(
        select(Prescription).where(Prescription.id == prescription_id)
    )
    rx = result.scalar_one_or_none()
    if not rx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Prescription not found")
    return rx


async def get_by_id(db: AsyncSession, prescription_id: str) -> PrescriptionOut:
    rx = await get_raw_by_id(db, prescription_id)
    return (await _enrich_prescriptions(db, [rx]))[0]
