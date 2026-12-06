"""
THE CURE – Idempotent Comprehensive Demo Dataset Seeder
======================================================
Safely populates Supabase PostgreSQL with realistic, interconnected fictional
healthcare demo data across Hospitals, Hospital Staff, Doctors, Doctor
Availability, Patients, Appointments, Symptoms, Symptom Analyses, Prescriptions,
Prescription Medicines, Medications, Medication Logs, Insurance Companies,
Insurance Staff, Insurance Policies, Insurance Claims, Claim Documents,
Claim Predictions, Claim Audit Logs, Journey States, and Notifications.

Rules:
- Preserves all existing user-created and existing seed records.
- Uses deterministic UUID5 identifiers + ON CONFLICT DO NOTHING so repeated
  runs never create duplicates or overwrite live user changes.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import uuid
from datetime import date, datetime, timedelta, timezone

import asyncpg
from passlib.context import CryptContext

DATABASE_URL = os.getenv(
    "SEED_DATABASE_URL",
    "postgresql://postgres:postgres@localhost:54322/postgres",
)

_PWD_CTX = CryptContext(schemes=["bcrypt"], deprecated="auto")
_NS = uuid.UUID("7f3b6a10-2c44-4d8e-9a11-551122334455")


def det_uuid(key: str) -> uuid.UUID:
    return uuid.uuid5(_NS, key)


async def seed() -> None:
    conn = await asyncpg.connect(DATABASE_URL)
    print("Connected to PostgreSQL:", DATABASE_URL.split("@")[-1])

    demo_pw_hash = _PWD_CTX.hash("Demo@2024")
    now = datetime.now(timezone.utc)
    today = date.today()

    # ------------------------------------------------------------------
    # 1. HOSPITALS (5 existing + 5 new = 10 total)
    # ------------------------------------------------------------------
    existing_hospitals_meta = {
        "EastCoast Medical Center": {
            "description": "Multi-specialty tertiary care hospital along Chennai Marina offering 24/7 emergency, cardiac, and outpatient excellence.",
            "departments": ["General Medicine", "Cardiology", "Neurology", "Orthopedics", "Emergency Care"],
            "facilities": ["24/7 Emergency & Trauma", "ICU & CCU", "MRI & CT Imaging", "Digital Pharmacy", "Cath Lab"],
            "operating_hours": {"weekdays": "08:00 - 21:00", "weekends": "09:00 - 18:00", "emergency": "24/7"},
        },
        "CityCare Hospital": {
            "description": "Modern clinical center in Bangalore specializing in preventive care, pediatrics, and minimally invasive surgery.",
            "departments": ["General Medicine", "Pediatrics", "Dermatology", "ENT", "Gynecology"],
            "facilities": ["NICU", "Outpatient Suites", "Diagnostic Lab", "Telehealth Wing", "Pharmacy"],
            "operating_hours": {"weekdays": "07:30 - 20:30", "weekends": "08:30 - 17:00", "emergency": "24/7"},
        },
        "Manakula Vinayagar Institute of Medical Sciences": {
            "description": "Academic medical institute and teaching hospital in Puducherry with comprehensive specialist clinics.",
            "departments": ["General Medicine", "Pulmonology", "Ophthalmology", "Orthopedics", "Endocrinology"],
            "facilities": ["Research Lab", "Pulmonary Function Lab", "Blood Bank", "Surgical Suites", "24/7 Pharmacy"],
            "operating_hours": {"weekdays": "08:00 - 20:00", "weekends": "09:00 - 14:00", "emergency": "24/7"},
        },
        "GreenLife Medical Center": {
            "description": "Patient-centered multispecialty hospital in Mumbai focusing on cardiac rehabilitation and chronic disease care.",
            "departments": ["Cardiology", "Endocrinology", "General Medicine", "Dermatology"],
            "facilities": ["Cardiac Rehab Center", "Echo & Stress Lab", "Dialysis Unit", "Diagnostic Lab"],
            "operating_hours": {"weekdays": "08:00 - 21:00", "weekends": "09:00 - 17:00", "emergency": "24/7"},
        },
        "Sunrise Speciality Hospital": {
            "description": "Coastal specialty center in Kochi known for neurology, women's health, and respiratory medicine.",
            "departments": ["Neurology", "Gynecology", "Pulmonology", "Pediatrics", "General Medicine"],
            "facilities": ["Stroke Unit", "Maternity Wing", "Sleep Lab", "Digital X-Ray", "24/7 Emergency"],
            "operating_hours": {"weekdays": "08:00 - 20:00", "weekends": "09:00 - 16:00", "emergency": "24/7"},
        },
    }

    for hname, meta in existing_hospitals_meta.items():
        await conn.execute(
            """
            UPDATE hospitals
            SET description = COALESCE(NULLIF(description, ''), $1),
                departments = CASE WHEN COALESCE(array_length(departments, 1), 0) = 0 THEN $2 ELSE departments END,
                facilities = CASE WHEN COALESCE(array_length(facilities, 1), 0) = 0 THEN $3 ELSE facilities END,
                operating_hours = CASE WHEN operating_hours IS NULL OR operating_hours = '{}'::jsonb THEN $4::jsonb ELSE operating_hours END
            WHERE name = $5
            """,
            meta["description"],
            meta["departments"],
            meta["facilities"],
            json.dumps(meta["operating_hours"]),
            hname,
        )

    new_hospitals = [
        {
            "name": "Kauvery Horizon Hospital",
            "reg": "LIC-KH-2024-006",
            "address": "42 Anna Nagar East, Chennai, Tamil Nadu, 600102",
            "city": "Chennai",
            "phone": "+91-44-26214400",
            "email": "care@kauveryhorizon.dev",
            "staff_email": "kauvery@thecure.dev",
            "staff_name": "Dr. Meenakshi Sundaram",
            "description": "Comprehensive multispecialty center in Anna Nagar with Tamil & English patient care teams.",
            "departments": ["General Medicine", "Cardiology", "Orthopedics", "ENT", "Dermatology"],
            "facilities": ["24/7 Emergency", "Digital Radiology", "Physiotherapy", "In-house Pharmacy"],
        },
        {
            "name": "Kovai Lifeline Medical Institute",
            "reg": "LIC-KL-2024-007",
            "address": "118 Avinashi Road, Coimbatore, Tamil Nadu, 641018",
            "city": "Coimbatore",
            "phone": "+91-422-2245500",
            "email": "contact@kovailifeline.dev",
            "staff_email": "kovai@thecure.dev",
            "staff_name": "Karthik Rajendran",
            "description": "Leading Coimbatore clinical hub for pulmonology, diabetes care, and outpatient surgery.",
            "departments": ["Pulmonology", "Endocrinology", "General Medicine", "Pediatrics"],
            "facilities": ["ICU", "Diabetes Clinic", "Sleep & Respiratory Lab", "Diagnostic Lab"],
        },
        {
            "name": "Meenakshi Care Speciality",
            "reg": "LIC-MC-2024-008",
            "address": "77 Bypass Road, Madurai, Tamil Nadu, 625016",
            "city": "Madurai",
            "phone": "+91-452-2388900",
            "email": "hello@meenakshicare.dev",
            "staff_email": "meenakshi@thecure.dev",
            "staff_name": "Senthil Nathan",
            "description": "Regional tertiary center serving southern Tamil Nadu with ophthalmology and neuro clinics.",
            "departments": ["Ophthalmology", "Neurology", "General Medicine", "Gynecology"],
            "facilities": ["Laser Eye Suite", "CT & MRI", "Maternity Care", "24/7 Pharmacy"],
        },
        {
            "name": "Cauvery Delta Health Center",
            "reg": "LIC-CD-2024-009",
            "address": "19 Thillai Nagar, Tiruchirappalli, Tamil Nadu, 620018",
            "city": "Tiruchirappalli",
            "phone": "+91-431-2740100",
            "email": "desk@cauverydelta.dev",
            "staff_email": "cauvery@thecure.dev",
            "staff_name": "Lakshmi Narayanan",
            "description": "Community-focused specialty hospital delivering accessible primary, pediatric, and cardiac care.",
            "departments": ["General Medicine", "Pediatrics", "Cardiology", "ENT"],
            "facilities": ["Pediatric Ward", "ECG & Echo", "Pathology Lab", "Ambulance Service"],
        },
        {
            "name": "Vellore Heritage Hospital",
            "reg": "LIC-VH-2024-010",
            "address": "90 Katpadi Road, Vellore, Tamil Nadu, 632004",
            "city": "Vellore",
            "phone": "+91-416-2227700",
            "email": "info@velloreheritage.dev",
            "staff_email": "vellore@thecure.dev",
            "staff_name": "Aravind Krishnan",
            "description": "Integrated multispecialty teaching and referral hospital in Vellore.",
            "departments": ["General Medicine", "Orthopedics", "Neurology", "Dermatology", "Endocrinology"],
            "facilities": ["Trauma Center", "Joint Replacement Unit", "MRI", "Rehabilitation Center"],
        },
    ]

    for idx, h in enumerate(new_hospitals, start=6):
        hid = det_uuid(f"hospital-{h['reg']}")
        uid = det_uuid(f"user-{h['staff_email']}")
        sid = det_uuid(f"hstaff-{h['staff_email']}")
        await conn.execute(
            """
            INSERT INTO hospitals (id, name, registration_number, address, city, phone, email, is_active, description, departments, facilities, operating_hours)
            VALUES ($1, $2, $3, $4, $5, $6, $7, true, $8, $9, $10, $11::jsonb)
            ON CONFLICT (registration_number) DO NOTHING
            """,
            hid, h["name"], h["reg"], h["address"], h["city"], h["phone"], h["email"],
            h["description"], h["departments"], h["facilities"],
            json.dumps({"weekdays": "08:00 - 20:00", "weekends": "09:00 - 17:00", "emergency": "24/7"}),
        )
        # Resolve actual hospital id if name/reg already existed
        actual_hid = await conn.fetchval(
            "SELECT id FROM hospitals WHERE registration_number = $1", h["reg"]
        )
        await conn.execute(
            """
            INSERT INTO users (id, email, password_hash, role, is_active)
            VALUES ($1, $2, $3, 'hospital_staff', true)
            ON CONFLICT (email) DO NOTHING
            """,
            uid, h["staff_email"], demo_pw_hash,
        )
        actual_uid = await conn.fetchval("SELECT id FROM users WHERE email = $1", h["staff_email"])
        await conn.execute(
            """
            INSERT INTO hospital_staff (id, user_id, hospital_id, full_name, job_title, department, is_active)
            VALUES ($1, $2, $3, $4, 'Hospital Administrator', 'Administration', true)
            ON CONFLICT (user_id) DO NOTHING
            """,
            sid, actual_uid, actual_hid, h["staff_name"],
        )

    # Fetch all hospitals map
    hospital_rows = await conn.fetch("SELECT id, name, city FROM hospitals ORDER BY created_at")
    hospitals_list = [dict(r) for r in hospital_rows]
    print(f"Hospitals ready: {len(hospitals_list)}")

    # ------------------------------------------------------------------
    # 2. INSURANCE COMPANIES (3 existing + 1 new = 4 total)
    # ------------------------------------------------------------------
    await conn.execute(
        """
        INSERT INTO insurance_companies (id, name, registration_number, contact_email, contact_phone, address, is_active)
        VALUES ($1, 'StarCare Health Assurance', 'REG-SC-2024-004', 'claims@starcareassurance.dev', '+91-44-45678900', '88 Greams Road, Chennai, 600006', true)
        ON CONFLICT (registration_number) DO NOTHING
        """,
        det_uuid("ins-company-starcare"),
    )
    sc_cid = await conn.fetchval(
        "SELECT id FROM insurance_companies WHERE registration_number = 'REG-SC-2024-004'"
    )
    sc_uid = det_uuid("user-starcare@thecure.dev")
    await conn.execute(
        """
        INSERT INTO users (id, email, password_hash, role, is_active)
        VALUES ($1, 'starcare@thecure.dev', $2, 'insurance_staff', true)
        ON CONFLICT (email) DO NOTHING
        """,
        sc_uid, demo_pw_hash,
    )
    actual_sc_uid = await conn.fetchval("SELECT id FROM users WHERE email = 'starcare@thecure.dev'")
    await conn.execute(
        """
        INSERT INTO insurance_staff (id, user_id, company_id, full_name, job_title, department, is_active)
        VALUES ($1, $2, $3, 'Divya Subramanian', 'Senior Claims Adjudicator', 'Claims', true)
        ON CONFLICT (user_id) DO NOTHING
        """,
        det_uuid("istaff-starcare"), actual_sc_uid, sc_cid,
    )

    ins_rows = await conn.fetch("SELECT id, name FROM insurance_companies ORDER BY created_at")
    companies_list = [dict(r) for r in ins_rows]
    print(f"Insurance companies ready: {len(companies_list)}")

    # ------------------------------------------------------------------
    # 3. DOCTORS (28 doctors across all 10 hospitals, 26 active + 2 inactive)
    # ------------------------------------------------------------------
    doctors_spec = [
        ("Dr. Arvind Narayanan", "General Medicine", "MD, MBBS", 14, 500, True, 0),
        ("Dr. Priya Balasubramanian", "Cardiology", "DM Cardiology, MD", 16, 1200, True, 0),
        ("Dr. Karthikeyan Vel", "Neurology", "DM Neurology, MBBS", 12, 1100, True, 0),
        ("Dr. Ananya Deshmukh", "Orthopedics", "MS Ortho, MBBS", 10, 850, True, 0),
        ("Dr. Vikramaditya Rao", "General Medicine", "MD Internal Medicine", 9, 450, True, 1),
        ("Dr. Sneha Kulkarni", "Pediatrics", "MD Pediatrics, DCH", 11, 600, True, 1),
        ("Dr. Rohan Menon", "Dermatology", "MD Dermatology", 8, 700, True, 1),
        ("Dr. Kavitha Iyer", "ENT", "MS ENT, MBBS", 13, 650, True, 1),
        ("Dr. Muthukumar S", "Pulmonology", "MD Pulmonary Medicine", 15, 900, True, 2),
        ("Dr. Janani Venkatesh", "Ophthalmology", "MS Ophthalmology", 9, 750, True, 2),
        ("Dr.Harishankar Pillai", "Endocrinology", "DM Endocrinology, MD", 12, 950, True, 2),
        ("Dr. Deepika Raj", "Cardiology", "DM Cardiology, MD", 14, 1300, True, 3),
        ("Dr. Siddharth Joshi", "General Medicine", "MBBS, DNB Medicine", 7, 500, True, 3),
        ("Dr. Nandini Nair", "Gynecology", "MS OBG, MBBS", 13, 800, True, 4),
        ("Dr. Ashok Varma", "Neurology", "DM Neurology", 17, 1250, True, 4),
        ("Dr. Tamilselvi R", "General Medicine", "MD, MBBS", 10, 450, True, 5),
        ("Dr. Senthil Kumar M", "Cardiology", "DM Cardiology", 14, 1100, True, 5),
        ("Dr. Bhavani Shankar", "Orthopedics", "MS Orthopedics", 11, 800, True, 5),
        ("Dr. Gayathri Natarajan", "Pulmonology", "MD Respiratory Med", 9, 750, True, 6),
        ("Dr. Pradeep Kumar V", "Endocrinology", "DM Endocrinology", 12, 900, True, 6),
        ("Dr.Revathi Sundar", "Ophthalmology", "MS Ophthalmology", 10, 650, True, 7),
        ("Dr. Vigneshwaran P", "Neurology", "DM Neurology", 8, 1000, True, 7),
        ("Dr. Kalaiselvi T", "Pediatrics", "MD Pediatrics", 11, 550, True, 8),
        ("Dr. Manoher Prabhu", "Cardiology", "DM Cardiology", 15, 1150, True, 8),
        ("Dr. Saranya Devi", "Dermatology", "MD Dermatology", 7, 600, True, 9),
        ("Dr. Raghuram K", "Orthopedics", "MS Orthopedics", 13, 850, True, 9),
        # 2 inactive doctors for active-only patient discovery testing
        ("Dr. Former Consultant", "General Medicine", "MBBS", 20, 400, False, 0),
        ("Dr. Sabbatical Specialist", "ENT", "MS ENT", 10, 600, False, 2),
    ]

    doctors_records = []
    for idx, (full_name, spec, qual, exp, fee, is_active, h_idx) in enumerate(doctors_spec, start=1):
        clean_name = full_name.replace("Dr.", "Dr. ").replace("  ", " ").strip()
        h = hospitals_list[h_idx % len(hospitals_list)]
        email = f"doctor{idx}@thecure.dev"
        lic = f"LIC-MED-2024-{idx:03d}"
        uid = det_uuid(f"doctor-user-{idx}")
        did = det_uuid(f"doctor-row-{idx}")

        await conn.execute(
            """
            INSERT INTO users (id, email, password_hash, role, is_active)
            VALUES ($1, $2, $3, 'doctor', $4)
            ON CONFLICT (email) DO NOTHING
            """,
            uid, email, demo_pw_hash, is_active,
        )
        actual_uid = await conn.fetchval("SELECT id FROM users WHERE email = $1", email)

        sched = {
            "days": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"] if idx % 2 == 1 else ["Mon", "Tue", "Wed", "Thu", "Fri"],
            "start": "09:00",
            "end": "17:00",
            "slot_minutes": 30,
        }
        await conn.execute(
            """
            INSERT INTO doctors (
                id, user_id, hospital_id, full_name, specialisation, license_number,
                qualification, experience_years, consultation_fee, is_active, is_available,
                department, phone, email, bio, availability_schedule
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $10, $5, $11, $12, $13, $14::jsonb)
            ON CONFLICT (license_number) DO NOTHING
            """,
            did, actual_uid, h["id"], clean_name, spec, lic, qual, exp, float(fee),
            is_active, f"+91-98400{idx:05d}", email,
            f"Senior {spec} specialist with {exp} years of clinical experience at {h['name']}.",
            json.dumps(sched),
        )
        actual_did = await conn.fetchval("SELECT id FROM doctors WHERE license_number = $1", lic)

        # Seed doctor_availability rows (Mon-Fri 09:00-13:00 and 14:00-17:00)
        for dow in range(0, 5):
            await conn.execute(
                """
                INSERT INTO doctor_availability (id, doctor_id, day_of_week, start_time, end_time, slot_duration_minutes, is_active)
                VALUES ($1, $2, $3, '09:00', '13:00', 30, $4)
                ON CONFLICT (doctor_id, day_of_week, start_time) DO NOTHING
                """,
                det_uuid(f"davail-{idx}-{dow}-am"), actual_did, dow, is_active,
            )
            await conn.execute(
                """
                INSERT INTO doctor_availability (id, doctor_id, day_of_week, start_time, end_time, slot_duration_minutes, is_active)
                VALUES ($1, $2, $3, '14:00', '17:00', 30, $4)
                ON CONFLICT (doctor_id, day_of_week, start_time) DO NOTHING
                """,
                det_uuid(f"davail-{idx}-{dow}-pm"), actual_did, dow, is_active,
            )

        doctors_records.append({
            "id": actual_did,
            "user_id": actual_uid,
            "hospital_id": h["id"],
            "hospital_name": h["name"],
            "full_name": clean_name,
            "specialisation": spec,
            "is_active": is_active,
        })

    active_doctors = [d for d in doctors_records if d["is_active"]]
    print(f"Doctors ready: {len(doctors_records)} (active: {len(active_doctors)})")

    # ------------------------------------------------------------------
    # 4. PATIENTS (35 fictional patients)
    # ------------------------------------------------------------------
    patient_names = [
        ("Arjun Ramamurthy", "male", "O+", "en", "1991-04-12", "Chennai"),
        ("Priya Dharshini", "female", "A+", "ta", "1988-09-21", "Chennai"),
        ("Karthik Subramanian", "male", "B+", "ta", "1983-01-15", "Coimbatore"),
        ("Divya Bharathi", "female", "AB+", "ta", "1995-07-04", "Madurai"),
        ("Surya Prakash", "male", "O-", "en", "1976-11-30", "Chennai"),
        ("Meera Krishnan", "female", "A-", "en", "1992-03-19", "Bangalore"),
        ("Vigneshwaran S", "male", "B+", "ta", "1998-06-25", "Puducherry"),
        ("Anitha Natarajan", "female", "O+", "ta", "1980-12-08", "Trichy"),
        ("Rajesh Khanna V", "male", "A+", "en", "1968-05-14", "Mumbai"),
        ("Keerthana Devi", "female", "B-", "ta", "1997-08-22", "Vellore"),
        ("Sathish Kumar R", "male", "O+", "ta", "1985-02-11", "Chennai"),
        ("Lavanya Mohan", "female", "A+", "en", "1993-10-03", "Kochi"),
        ("Bala Murugan", "male", "AB-", "ta", "1972-07-17", "Madurai"),
        ("Shruthi Haasan P", "female", "O+", "en", "1999-01-29", "Chennai"),
        ("Gokul Nath", "male", "B+", "en", "1990-06-10", "Coimbatore"),
        ("Pavithra Selvam", "female", "A+", "ta", "1986-04-05", "Salem"),
        ("Harish Raghavan", "male", "O+", "en", "1979-09-14", "Bangalore"),
        ("Nithya Menon", "female", "B+", "en", "1994-11-27", "Kochi"),
        ("Dinesh Karthik M", "male", "A+", "ta", "1987-03-08", "Chennai"),
        ("Ramya Krishnan K", "female", "O-", "ta", "1964-08-19", "Chennai"),
        ("Pravin Kumar T", "male", "B+", "en", "1996-12-01", "Vellore"),
        ("Swathi Senthil", "female", "AB+", "ta", "1991-05-23", "Trichy"),
        ("Naveen Chandran", "male", "O+", "en", "1982-10-16", "Mumbai"),
        ("Aishwarya Rajesh", "female", "A+", "ta", "1989-02-28", "Chennai"),
        ("Balaji Venkat", "male", "B-", "en", "1974-06-07", "Puducherry"),
        ("Kaviya Maran", "female", "O+", "ta", "1995-03-14", "Chennai"),
        ("Manoj Prabhakar", "male", "A-", "en", "1969-11-09", "Coimbatore"),
        ("Subiksha R", "female", "B+", "ta", "2000-04-20", "Madurai"),
        ("Srinivasan Iyer", "male", "O+", "en", "1959-07-30", "Chennai"),
        ("Janaki Ammal", "female", "A+", "ta", "1962-01-12", "Vellore"),
        ("Vikram Seth", "male", "B+", "en", "1984-08-03", "Bangalore"),
        ("Deepa Lakshmi", "female", "O+", "ta", "1990-12-24", "Chennai"),
        ("Ashwin Ravichandran", "male", "AB+", "en", "1986-09-17", "Chennai"),
        ("Pooja Hegde K", "female", "A+", "en", "1993-05-11", "Mumbai"),
        ("Tamizh Selvan", "male", "O+", "ta", "1981-07-02", "Chennai"),
    ]

    sample_histories = [
        "Seasonal allergic rhinitis; non-smoker",
        "Mild hypertension managed with lifestyle modification",
        "Type 2 diabetes mellitus diagnosed 2021; well controlled",
        "History of childhood asthma; occasional wheezing",
        "No chronic conditions; annual preventive check-up",
        "Migraine episodes (2-3/month); sensitive to bright light",
    ]
    sample_allergies = [
        ["Penicillin"],
        ["Sulfa drugs", "Dust mites"],
        [],
        ["Peanuts"],
        ["Ibuprofen"],
    ]

    patients_records = []
    for idx, (fname, gender, btype, lang, dob_str, city) in enumerate(patient_names, start=1):
        email = f"patient{idx}@thecure.dev"
        pnum = f"PAT-2024-{idx:04d}"
        uid = det_uuid(f"patient-user-{idx}")
        pid = det_uuid(f"patient-prof-{idx}")
        dob_val = date.fromisoformat(dob_str)

        await conn.execute(
            """
            INSERT INTO users (id, email, password_hash, role, is_active)
            VALUES ($1, $2, $3, 'patient', true)
            ON CONFLICT (email) DO NOTHING
            """,
            uid, email, demo_pw_hash,
        )
        actual_uid = await conn.fetchval("SELECT id FROM users WHERE email = $1", email)

        await conn.execute(
            """
            INSERT INTO patient_profiles (
                id, user_id, patient_number, full_name, date_of_birth, phone, gender,
                address, emergency_contact_name, emergency_contact_phone,
                medical_history, allergies, current_medications, preferred_language, blood_type
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15)
            ON CONFLICT (user_id) DO NOTHING
            """,
            pid, actual_uid, pnum, fname, dob_val, f"+91-97900{idx:05d}", gender,
            f"{10 + idx} Main Street, {city}", f"Family Contact ({fname.split()[0]})",
            f"+91-98401{idx:05d}", sample_histories[idx % len(sample_histories)],
            sample_allergies[idx % len(sample_allergies)],
            ["Metformin 500mg"] if idx % 3 == 0 else [],
            lang, btype,
        )
        patients_records.append({
            "user_id": actual_uid,
            "full_name": fname,
            "patient_number": pnum,
            "language": lang,
        })

    print(f"Patients ready: {len(patients_records)}")

    # ------------------------------------------------------------------
    # 5. APPOINTMENTS (48 appointments across statuses and dates)
    # ------------------------------------------------------------------
    reasons = [
        "Persistent fever and headache for 3 days",
        "Chest discomfort and shortness of breath on exertion",
        "Routine annual cardiac follow-up",
        "Skin rash and itching on arms",
        "Pediatric fever and cough evaluation",
        "Knee joint pain after walking",
        "Blurred vision and eye strain",
        "Recurring migraine and dizziness",
        "Sore throat and ear ache",
        "Diabetes blood sugar review",
    ]
    appt_statuses = [
        "confirmed", "confirmed", "pending", "pending", "completed",
        "completed", "completed", "rejected", "cancelled", "confirmed",
    ]
    appointments_records = []

    for i in range(48):
        p = patients_records[i % len(patients_records)]
        d = active_doctors[i % len(active_doctors)]
        st = appt_statuses[i % len(appt_statuses)]

        if i < 8:
            # Today's appointments
            appt_dt = now.replace(hour=9 + (i % 8), minute=0 if i % 2 == 0 else 30, second=0, microsecond=0)
        elif st in ("pending", "confirmed"):
            # Upcoming in next 1..10 days
            appt_dt = (now + timedelta(days=1 + (i % 10))).replace(
                hour=9 + (i % 7), minute=30 if i % 2 else 0, second=0, microsecond=0
            )
        else:
            # Past in last 1..25 days
            appt_dt = (now - timedelta(days=1 + (i % 25))).replace(
                hour=10 + (i % 6), minute=0, second=0, microsecond=0
            )

        aid = det_uuid(f"appt-{i + 1}")
        notes = "Consultation completed. Prescription issued." if st == "completed" else None
        rej = "Doctor unavailable during requested hour; please pick another slot." if st == "rejected" else None

        await conn.execute(
            """
            INSERT INTO appointments (id, patient_id, doctor_id, hospital_id, scheduled_at, status, reason, notes, rejection_reason, consultation_summary)
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10)
            ON CONFLICT (id) DO NOTHING
            """,
            aid, p["user_id"], d["user_id"], d["hospital_id"], appt_dt, st,
            reasons[i % len(reasons)], notes, rej,
            "Vitals stable. Advised medication and 2-week follow-up." if st == "completed" else None,
        )
        appointments_records.append({
            "id": aid,
            "patient_id": p["user_id"],
            "patient_name": p["full_name"],
            "doctor_user_id": d["user_id"],
            "doctor_name": d["full_name"],
            "hospital_id": d["hospital_id"],
            "hospital_name": d["hospital_name"],
            "status": st,
            "scheduled_at": appt_dt,
        })

    print(f"Appointments seeded: {len(appointments_records)}")

    # ------------------------------------------------------------------
    # 6. PRESCRIPTIONS (24), MEDICINES, MEDICATIONS & LOGS
    # ------------------------------------------------------------------
    med_templates = [
        [
            ("Paracetamol", "500mg", "twice daily", "5 days", "Take after meals", True, False, True),
            ("Cetirizine", "10mg", "once daily", "7 days", "Take at bedtime", False, False, True),
        ],
        [
            ("Amoxicillin", "500mg", "three times daily", "5 days", "Complete full course", True, True, True),
            ("Pantoprazole", "40mg", "once daily", "10 days", "Before breakfast", True, False, False),
        ],
        [
            ("Metformin", "500mg", "twice daily", "30 days", "With morning & evening meals", True, False, True),
            ("Atorvastatin", "10mg", "once daily", "30 days", "At night", False, False, True),
        ],
        [
            ("Azithromycin", "500mg", "once daily", "3 days", "1 hour before food", True, False, False),
            ("Dolo 650", "650mg", "twice daily", "4 days", "If fever > 100F", True, False, True),
        ],
    ]

    completed_appts = [a for a in appointments_records if a["status"] == "completed"]
    prescriptions_records = []

    for i in range(24):
        appt = completed_appts[i % len(completed_appts)]
        p = patients_records[i % len(patients_records)] if i >= len(completed_appts) else {
            "user_id": appt["patient_id"], "full_name": appt["patient_name"]
        }
        meds = med_templates[i % len(med_templates)]
        rx_id = det_uuid(f"rx-{i + 1}")
        rx_date = today - timedelta(days=(i % 20) + 1)
        raw_ocr = (
            f"{appt['hospital_name']}\n"
            f"{appt['doctor_name']}\n"
            f"Patient: {p['full_name']}\n"
            f"Date: {rx_date.isoformat()}\n\nRx:\n"
            + "\n".join(f"- {m[0]} {m[1]} ({m[2]}) for {m[3]} — {m[4]}" for m in meds)
        )
        structured = {
            "doctor_name": appt["doctor_name"],
            "date": rx_date.isoformat(),
            "diagnosis": "Acute viral fever & upper respiratory care" if i % 2 == 0 else "Chronic metabolic & preventive care",
            "medications": [
                {
                    "name": m[0], "dosage": m[1], "frequency": m[2],
                    "duration": m[3], "instructions": m[4],
                }
                for m in meds
            ],
            "notes": "Hydrate well and return if symptoms worsen.",
        }
        is_verified = (i % 4 != 3)

        await conn.execute(
            """
            INSERT INTO prescriptions (
                id, patient_id, doctor_id, hospital_id, appointment_id,
                prescription_date, diagnosis, notes, raw_ocr_text,
                structured_data, confidence_score, is_verified, verified_at, doctor_name
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10::jsonb, $11, $12, $13, $14)
            ON CONFLICT (id) DO NOTHING
            """,
            rx_id, p["user_id"], appt["doctor_user_id"], appt["hospital_id"], appt["id"],
            rx_date, structured["diagnosis"], structured["notes"], raw_ocr,
            json.dumps(structured), 94.5 if is_verified else 82.0, is_verified,
            now - timedelta(days=1) if is_verified else None, appt["doctor_name"],
        )
        prescriptions_records.append(rx_id)

        for m_idx, m in enumerate(meds):
            pm_id = det_uuid(f"rxmed-{i + 1}-{m_idx}")
            await conn.execute(
                """
                INSERT INTO prescription_medicines (id, prescription_id, medicine_name, dosage, frequency, duration, instructions)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
                ON CONFLICT (id) DO NOTHING
                """,
                pm_id, rx_id, m[0], m[1], m[2], m[3], m[4],
            )

            med_id = det_uuid(f"medsched-{i + 1}-{m_idx}")
            times = []
            if m[5]:
                times.append("08:00")
            if m[6]:
                times.append("13:00")
            if m[7]:
                times.append("21:00")
            end_d = rx_date + timedelta(days=30 if "30" in m[3] else 7)
            await conn.execute(
                """
                INSERT INTO medications (
                    id, patient_id, prescription_id, medicine_name, dosage, frequency,
                    scheduled_times, start_date, end_date, is_active, instructions,
                    morning, afternoon, night
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14)
                ON CONFLICT (id) DO NOTHING
                """,
                med_id, p["user_id"], rx_id, m[0], m[1], m[2], times,
                rx_date, end_d, end_d >= today, m[4], m[5], m[6], m[7],
            )
            # Add a medication log entry
            log_id = det_uuid(f"medlog-{i + 1}-{m_idx}")
            was_taken = (i + m_idx) % 3 != 0
            await conn.execute(
                """
                INSERT INTO medication_logs (id, medication_id, patient_id, scheduled_time, was_taken, taken_at, status, notes)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                ON CONFLICT (id) DO NOTHING
                """,
                log_id, med_id, p["user_id"], now - timedelta(hours=6),
                was_taken, now - timedelta(hours=5, minutes=45) if was_taken else None,
                "taken" if was_taken else "missed",
                "Taken on schedule" if was_taken else "Missed morning dose",
            )

    print(f"Prescriptions seeded: {len(prescriptions_records)}")

    # ------------------------------------------------------------------
    # 7. INSURANCE POLICIES (32), CLAIMS (25), PREDICTIONS (22), DOCS & AUDIT
    # ------------------------------------------------------------------
    policy_types = [
        ("Comprehensive", 500000.0, 14500.0, 2000.0),
        ("Family Floater", 1000000.0, 24000.0, 5000.0),
        ("Basic", 200000.0, 7200.0, 1500.0),
        ("Senior Care", 750000.0, 28500.0, 3000.0),
    ]
    policies_records = []
    for idx in range(32):
        p = patients_records[idx % len(patients_records)]
        comp = companies_list[idx % len(companies_list)]
        pt = policy_types[idx % len(policy_types)]
        pol_id = det_uuid(f"policy-{idx + 1}")
        pol_num = f"POL-2024-{comp['name'][:2].upper()}-{idx + 1:04d}"
        is_act = idx < 29  # 3 expired policies for testing eligibility checks
        s_date = today - timedelta(days=180)
        e_date = today + timedelta(days=185) if is_act else today - timedelta(days=15)

        await conn.execute(
            """
            INSERT INTO insurance_policies (
                id, patient_id, company_id, policy_number, policy_type,
                coverage_amount, start_date, end_date, is_active,
                premium_amount, deductible_amount
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
            ON CONFLICT (policy_number) DO NOTHING
            """,
            pol_id, p["user_id"], comp["id"], pol_num, pt[0],
            pt[1], s_date, e_date, is_act, pt[2], pt[3],
        )
        actual_pol_id = await conn.fetchval(
            "SELECT id FROM insurance_policies WHERE policy_number = $1", pol_num
        )
        policies_records.append({
            "id": actual_pol_id,
            "patient_id": p["user_id"],
            "patient_name": p["full_name"],
            "company_id": comp["id"],
            "company_name": comp["name"],
            "policy_number": pol_num,
            "policy_type": pt[0],
            "coverage_amount": pt[1],
            "is_active": is_act,
        })

    claim_statuses = [
        "pending", "under_review", "approved", "approved", "rejected",
        "additional_info_required", "paid", "pending", "under_review", "approved",
    ]
    treatments = [
        "Outpatient cardiac evaluation, ECG, Echocardiogram & lipid panel",
        "Acute febrile illness management, blood panel & 3-day observation",
        "Orthopedic knee injury MRI, bracing and physiotherapy sessions",
        "Neurological migraine workup & CT scan",
        "Pulmonary function test, chest X-ray & nebulization therapy",
        "Diabetes complication screening & specialist consultation",
    ]

    for i in range(25):
        pol = policies_records[i % len(policies_records)]
        appt = appointments_records[i % len(appointments_records)]
        st = claim_statuses[i % len(claim_statuses)]
        claim_num = f"CLM-2024-{i + 1:05d}"
        cid = det_uuid(f"claim-{i + 1}")
        amount = float(2500 + (i * 1750) % 45000)
        approved_amt = amount * 0.9 if st in ("approved", "paid") else None
        sub_at = now - timedelta(days=(25 - i))
        res_at = sub_at + timedelta(days=2) if st in ("approved", "rejected", "paid") else None
        rej_reason = "Policy inactive at date of service / missing itemized hospital invoice." if st == "rejected" else None

        is_elig = pol["is_active"] and amount <= pol["coverage_amount"] and st != "rejected"
        pred_status = "eligible" if is_elig else ("manual_review" if amount > 30000 else "ineligible")
        prob = 0.89 if is_elig else (0.58 if pred_status == "manual_review" else 0.24)
        risk_lvl = "low" if prob >= 0.75 else ("medium" if prob >= 0.5 else "high")

        await conn.execute(
            """
            INSERT INTO insurance_claims (
                id, patient_id, hospital_id, company_id, policy_id, appointment_id,
                claim_number, claim_amount, amount_approved, treatment_details,
                predicted_status, actual_status, approval_probability,
                submitted_at, resolved_at, rejection_reason, review_comments
            )
            VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13, $14, $15, $16, $17)
            ON CONFLICT (claim_number) DO NOTHING
            """,
            cid, pol["patient_id"], appt["hospital_id"], pol["company_id"], pol["id"], appt["id"],
            claim_num, amount, approved_amt, treatments[i % len(treatments)],
            pred_status, st, round(prob * 100, 2), sub_at, res_at, rej_reason,
            "Verified discharge summary and itemized bill." if st in ("approved", "paid") else None,
        )
        actual_cid = await conn.fetchval(
            "SELECT id FROM insurance_claims WHERE claim_number = $1", claim_num
        )

        # Claim document
        await conn.execute(
            """
            INSERT INTO claim_documents (id, claim_id, file_path, file_name, file_type, ocr_text, ocr_confidence, uploaded_at)
            VALUES ($1, $2, $3, $4, '.pdf', $5, 93.4, $6)
            ON CONFLICT (id) DO NOTHING
            """,
            det_uuid(f"cdoc-{i + 1}"), actual_cid,
            f"claim-documents/{claim_num}-invoice.pdf",
            f"{claim_num}-hospital-bill.pdf",
            f"Hospital Invoice | {appt['hospital_name']} | Patient: {pol['patient_name']} | Total Billed: INR {amount:.2f}",
            sub_at,
        )

        # Claim prediction (seed 22 predictions)
        if i < 22:
            indicators = (
                ["Active policy verified", "Amount within coverage limit", "Supporting invoice attached"]
                if is_elig
                else ["Policy validity or high-claim threshold flag", "Requires itemized diagnostic verification"]
            )
            factors = [
                {"factor": "Policy Status", "impact": "positive" if pol["is_active"] else "negative", "detail": f"{pol['policy_type']} ({'Active' if pol['is_active'] else 'Expired'})"},
                {"factor": "Claim vs Coverage Ratio", "impact": "positive" if amount < 30000 else "neutral", "detail": f"INR {amount:,.0f} / INR {pol['coverage_amount']:,.0f}"},
                {"factor": "Hospital & Clinical Documentation", "impact": "positive", "detail": "Linked appointment & hospital invoice present"},
            ]
            await conn.execute(
                """
                INSERT INTO claim_predictions (
                    id, claim_id, predicted_outcome, is_eligible, confidence,
                    risk_level, risk_indicators, contributing_factors,
                    recommended_amount, model_name, created_at
                )
                VALUES ($1, $2, $3, $4, $5, $6, $7::jsonb, $8::jsonb, $9, 'the-cure-claim-assessor-v1', $10)
                ON CONFLICT (id) DO NOTHING
                """,
                det_uuid(f"cpred-{i + 1}"), actual_cid, pred_status, is_elig, prob,
                risk_lvl, json.dumps(indicators), json.dumps(factors),
                round(amount * 0.92, 2) if is_elig else 0.0, sub_at + timedelta(minutes=2),
            )

        # Audit log
        await conn.execute(
            """
            INSERT INTO claim_audit_logs (id, claim_id, actor_role, action, previous_status, new_status, comments, created_at)
            VALUES ($1, $2, 'hospital_staff', 'claim_submitted', NULL, 'pending', 'Claim submitted with supporting documents.', $3)
            ON CONFLICT (id) DO NOTHING
            """,
            det_uuid(f"caudit-sub-{i + 1}"), actual_cid, sub_at,
        )
        if st != "pending":
            await conn.execute(
                """
                INSERT INTO claim_audit_logs (id, claim_id, actor_role, action, previous_status, new_status, comments, created_at)
                VALUES ($1, $2, 'insurance_staff', $3, 'pending', $4, $5, $6)
                ON CONFLICT (id) DO NOTHING
                """,
                det_uuid(f"caudit-rev-{i + 1}"), actual_cid,
                f"status_changed_to_{st}", st,
                rej_reason or "Reviewed by claims adjudicator.", res_at or (sub_at + timedelta(hours=12)),
            )

    print("Insurance policies (32), claims (25), predictions (22) seeded.")

    # ------------------------------------------------------------------
    # 8. SYMPTOMS, ANALYSES, JOURNEY STATES, NOTIFICATIONS
    # ------------------------------------------------------------------
    sample_symptoms = [
        ("High fever, body ache and mild cough for 2 days", "moderate", 6, "en_IN", False, "medium", "General Medicine", False),
        ("கடுமையான தலைவலி மற்றும் மயக்கம் இரண்டு நாட்களாக உள்ளது", "moderate", 7, "ta_IN", True, "medium", "Neurology", False),
        ("Persistent skin rash on forearm with itching", "mild", 3, "en_IN", False, "low", "Dermatology", False),
        ("Sharp chest tightness and breathlessness", "critical", 9, "en_IN", False, "critical", "Cardiology", True),
        ("தொண்டை வலி மற்றும் காய்ச்சல்", "mild", 4, "ta_IN", True, "low", "ENT", False),
    ]
    for i, (desc, sev_txt, sev_num, lang, voice, urg, spec, emerg) in enumerate(sample_symptoms * 3):
        p = patients_records[i % len(patients_records)]
        sid = det_uuid(f"sym-{i + 1}")
        rep_at = now - timedelta(days=(i % 7) + 1)
        assessment_payload = {
            "urgency_level": urg,
            "assessment": f"Preliminary triage suggests consulting a {spec} specialist based on reported symptoms.",
            "recommended_actions": (
                ["Seek emergency care immediately.", "Do not delay visiting nearest ER."]
                if emerg
                else ["Schedule a doctor consultation", "Monitor symptoms and stay hydrated"]
            ),
            "recommended_specialty": spec,
            "emergency_warning": emerg,
        }
        await conn.execute(
            """
            INSERT INTO symptoms (id, patient_id, description, severity, severity_score, duration, voice_input_used, language_used, ai_assessment, reported_at, created_at)
            VALUES ($1, $2, $3, $4, $5, '2 days', $6, $7, $8::jsonb, $9, $9)
            ON CONFLICT (id) DO NOTHING
            """,
            sid, p["user_id"], desc, sev_txt, sev_num, voice, lang, json.dumps(assessment_payload), rep_at,
        )
        await conn.execute(
            """
            INSERT INTO symptom_analyses (id, symptom_id, agent_assessment, recommended_actions, urgency_level, recommended_specialty, emergency_warning, created_at)
            VALUES ($1, $2, $3, $4::jsonb, $5, $6, $7, $8)
            ON CONFLICT (symptom_id) DO NOTHING
            """,
            det_uuid(f"syma-{i + 1}"), sid, assessment_payload["assessment"],
            json.dumps(assessment_payload["recommended_actions"]), urg, spec, emerg, rep_at,
        )

    phases = ["intake", "appointment", "prescription", "medication", "insurance", "completed"]
    for idx, p in enumerate(patients_records[:15]):
        ph = phases[idx % len(phases)]
        await conn.execute(
            """
            INSERT INTO journey_states (id, patient_id, current_phase, completed_phases, agent_context, digital_twin_data, last_updated)
            VALUES ($1, $2, $3, $4, $5::jsonb, $5::jsonb, $6)
            ON CONFLICT (patient_id) DO NOTHING
            """,
            det_uuid(f"journey-{idx + 1}"), p["user_id"], ph, phases[: idx % len(phases)],
            json.dumps({"preferred_language": p["language"], "last_phase": ph}), now,
        )

    for idx, p in enumerate(patients_records[:12]):
        await conn.execute(
            """
            INSERT INTO notifications (id, user_id, title, message, type, is_read, created_at)
            VALUES ($1, $2, $3, $4, 'info', false, $5)
            ON CONFLICT (id) DO NOTHING
            """,
            det_uuid(f"notif-p-{idx + 1}"), p["user_id"],
            "Appointment & Care Update",
            f"Welcome {p['full_name']}! Your patient journey dashboard and reminders are active.",
            now - timedelta(hours=idx + 1),
        )

    await conn.close()
    print("Demo dataset seeding completed successfully!")


if __name__ == "__main__":
    asyncio.run(seed())
