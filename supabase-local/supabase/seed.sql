-- =============================================================================
-- THE CURE – Seed Data
-- File: seed.sql
-- Test password for ALL seed users: TestPass123!
-- Bcrypt hash (cost=12): $2b$12$lWaqTxRqHMTlFfBiq0SxX.exwph7L8s7/dyQgB6KQR0KL4F2kZ6yS
-- =============================================================================

-- ---------------------------------------------------------------------------
-- USERS
-- ---------------------------------------------------------------------------

-- Admin
INSERT INTO users (id, email, role, password_hash) VALUES
  ('00000000-0000-0000-0000-000000000001',
   'admin@thecure.local',
   'admin',
   '$2b$12$lWaqTxRqHMTlFfBiq0SxX.exwph7L8s7/dyQgB6KQR0KL4F2kZ6yS');

-- Doctor 1
INSERT INTO users (id, email, role, password_hash) VALUES
  ('00000000-0000-0000-0000-000000000002',
   'dr.smith@thecure.local',
   'doctor',
   '$2b$12$lWaqTxRqHMTlFfBiq0SxX.exwph7L8s7/dyQgB6KQR0KL4F2kZ6yS');

-- Doctor 2
INSERT INTO users (id, email, role, password_hash) VALUES
  ('00000000-0000-0000-0000-000000000003',
   'dr.jones@thecure.local',
   'doctor',
   '$2b$12$lWaqTxRqHMTlFfBiq0SxX.exwph7L8s7/dyQgB6KQR0KL4F2kZ6yS');

-- Hospital Staff 1
INSERT INTO users (id, email, role, password_hash) VALUES
  ('00000000-0000-0000-0000-000000000004',
   'staff1@hospital.local',
   'hospital_staff',
   '$2b$12$lWaqTxRqHMTlFfBiq0SxX.exwph7L8s7/dyQgB6KQR0KL4F2kZ6yS');

-- Hospital Staff 2
INSERT INTO users (id, email, role, password_hash) VALUES
  ('00000000-0000-0000-0000-000000000005',
   'staff2@hospital.local',
   'hospital_staff',
   '$2b$12$lWaqTxRqHMTlFfBiq0SxX.exwph7L8s7/dyQgB6KQR0KL4F2kZ6yS');

-- Insurance Staff
INSERT INTO users (id, email, role, password_hash) VALUES
  ('00000000-0000-0000-0000-000000000006',
   'staff@insure.local',
   'insurance_staff',
   '$2b$12$lWaqTxRqHMTlFfBiq0SxX.exwph7L8s7/dyQgB6KQR0KL4F2kZ6yS');

-- Patient 1
INSERT INTO users (id, email, role, password_hash) VALUES
  ('00000000-0000-0000-0000-000000000007',
   'patient1@example.com',
   'patient',
   '$2b$12$lWaqTxRqHMTlFfBiq0SxX.exwph7L8s7/dyQgB6KQR0KL4F2kZ6yS');

-- Patient 2
INSERT INTO users (id, email, role, password_hash) VALUES
  ('00000000-0000-0000-0000-000000000008',
   'patient2@example.com',
   'patient',
   '$2b$12$lWaqTxRqHMTlFfBiq0SxX.exwph7L8s7/dyQgB6KQR0KL4F2kZ6yS');

-- ---------------------------------------------------------------------------
-- HOSPITAL
-- ---------------------------------------------------------------------------

INSERT INTO hospitals (id, name, registration_number, address, phone, email) VALUES
  ('10000000-0000-0000-0000-000000000001',
   'City General Hospital',
   'HOSP-2024-001',
   '123 Medical Centre Road, Chennai, TN 600001',
   '+91-44-12345678',
   'admin@citygeneralhospital.local');

-- ---------------------------------------------------------------------------
-- HOSPITAL STAFF
-- ---------------------------------------------------------------------------

INSERT INTO hospital_staff (id, user_id, hospital_id, department, job_title) VALUES
  ('20000000-0000-0000-0000-000000000001',
   '00000000-0000-0000-0000-000000000004',
   '10000000-0000-0000-0000-000000000001',
   'Administration',
   'Patient Coordinator'),
  ('20000000-0000-0000-0000-000000000002',
   '00000000-0000-0000-0000-000000000005',
   '10000000-0000-0000-0000-000000000001',
   'Outpatient',
   'Receptionist');

-- ---------------------------------------------------------------------------
-- DOCTORS
-- ---------------------------------------------------------------------------

INSERT INTO doctors (id, user_id, hospital_id, specialisation, license_number, is_available) VALUES
  ('30000000-0000-0000-0000-000000000001',
   '00000000-0000-0000-0000-000000000002',
   '10000000-0000-0000-0000-000000000001',
   'General Medicine',
   'LIC-TN-2024-001',
   true),
  ('30000000-0000-0000-0000-000000000002',
   '00000000-0000-0000-0000-000000000003',
   '10000000-0000-0000-0000-000000000001',
   'Cardiology',
   'LIC-TN-2024-002',
   true);

-- ---------------------------------------------------------------------------
-- INSURANCE COMPANY
-- ---------------------------------------------------------------------------

INSERT INTO insurance_companies (id, name, registration_number, contact_email, contact_phone) VALUES
  ('40000000-0000-0000-0000-000000000001',
   'SecureHealth Insurance',
   'INS-2024-001',
   'claims@securehealth.local',
   '+91-44-98765432');

-- ---------------------------------------------------------------------------
-- INSURANCE STAFF
-- ---------------------------------------------------------------------------

INSERT INTO insurance_staff (id, user_id, company_id, job_title) VALUES
  ('50000000-0000-0000-0000-000000000001',
   '00000000-0000-0000-0000-000000000006',
   '40000000-0000-0000-0000-000000000001',
   'Claims Analyst');

-- ---------------------------------------------------------------------------
-- PATIENT PROFILES
-- ---------------------------------------------------------------------------

INSERT INTO patient_profiles (id, user_id, full_name, date_of_birth, gender, phone, address, blood_type, allergies) VALUES
  ('60000000-0000-0000-0000-000000000001',
   '00000000-0000-0000-0000-000000000007',
   'Arjun Raj',
   '1990-05-15',
   'male',
   '+91-98765-00001',
   '45 Gandhi Nagar, Chennai, TN 600020',
   'O+',
   ARRAY['Penicillin']),
  ('60000000-0000-0000-0000-000000000002',
   '00000000-0000-0000-0000-000000000008',
   'Priya Sharma',
   '1985-11-23',
   'female',
   '+91-98765-00002',
   '78 Anna Salai, Chennai, TN 600002',
   'A+',
   ARRAY[]::TEXT[]);

-- ---------------------------------------------------------------------------
-- APPOINTMENTS
-- ---------------------------------------------------------------------------

-- Pending appointment
INSERT INTO appointments (id, patient_id, doctor_id, hospital_id, scheduled_at, status, reason) VALUES
  ('70000000-0000-0000-0000-000000000001',
   '60000000-0000-0000-0000-000000000001',
   '30000000-0000-0000-0000-000000000001',
   '10000000-0000-0000-0000-000000000001',
   now() + INTERVAL '2 days',
   'pending',
   'Persistent headache and fever for 3 days');

-- Completed appointment
INSERT INTO appointments (id, patient_id, doctor_id, hospital_id, scheduled_at, status, reason, notes) VALUES
  ('70000000-0000-0000-0000-000000000002',
   '60000000-0000-0000-0000-000000000002',
   '30000000-0000-0000-0000-000000000001',
   '10000000-0000-0000-0000-000000000001',
   now() - INTERVAL '5 days',
   'completed',
   'Routine check-up',
   'Patient in good health. Blood pressure normal. Follow-up in 6 months.');

-- ---------------------------------------------------------------------------
-- PRESCRIPTIONS (with dummy OCR text)
-- ---------------------------------------------------------------------------

INSERT INTO prescriptions (id, appointment_id, doctor_id, patient_id, raw_ocr_text, structured_data, confidence_score, is_verified, verified_at) VALUES
  ('80000000-0000-0000-0000-000000000001',
   '70000000-0000-0000-0000-000000000002',
   '30000000-0000-0000-0000-000000000001',
   '60000000-0000-0000-0000-000000000002',
   'City General Hospital
Dr. A. Smith (MD) | Reg: LIC-TN-2024-001
Date: ' || to_char(now() - INTERVAL '5 days', 'DD/MM/YYYY') || '
Patient: Priya Sharma

Rx:
1. Paracetamol 500mg - 1 tablet twice daily after meals for 5 days
2. Vitamin D3 1000IU - 1 capsule once daily for 30 days

Advice: Rest, drink plenty of fluids. Return if symptoms persist.',
   '{
     "medications": [
       {
         "name": "Paracetamol",
         "dosage": "500mg",
         "frequency": "twice daily",
         "duration": "5 days",
         "instructions": "after meals"
       },
       {
         "name": "Vitamin D3",
         "dosage": "1000IU",
         "frequency": "once daily",
         "duration": "30 days",
         "instructions": ""
       }
     ],
     "doctor_name": "Dr. A. Smith",
     "date": "' || to_char(now() - INTERVAL '5 days', 'YYYY-MM-DD') || '",
     "diagnosis": "Routine check-up",
     "notes": "Rest, drink plenty of fluids."
   }'::jsonb,
   0.92,
   true,
   now() - INTERVAL '4 days');

-- ---------------------------------------------------------------------------
-- MEDICATION SCHEDULES
-- ---------------------------------------------------------------------------

INSERT INTO medication_schedules (id, prescription_id, patient_id, medication_name, dosage, frequency, start_date, end_date, is_active) VALUES
  ('90000000-0000-0000-0000-000000000001',
   '80000000-0000-0000-0000-000000000001',
   '60000000-0000-0000-0000-000000000002',
   'Paracetamol',
   '500mg',
   'twice daily',
   (now() - INTERVAL '5 days')::date,
   (now())::date,
   false),
  ('90000000-0000-0000-0000-000000000002',
   '80000000-0000-0000-0000-000000000001',
   '60000000-0000-0000-0000-000000000002',
   'Vitamin D3',
   '1000IU',
   'once daily',
   (now() - INTERVAL '5 days')::date,
   (now() + INTERVAL '25 days')::date,
   true);

-- ---------------------------------------------------------------------------
-- PATIENT INSURANCE
-- ---------------------------------------------------------------------------

INSERT INTO patient_insurance (id, patient_id, company_id, policy_number, coverage_type, valid_from, valid_until, is_active) VALUES
  ('a0000000-0000-0000-0000-000000000001',
   '60000000-0000-0000-0000-000000000001',
   '40000000-0000-0000-0000-000000000001',
   'POL-2024-ARJ-001',
   'Comprehensive',
   '2024-01-01',
   '2024-12-31',
   true),
  ('a0000000-0000-0000-0000-000000000002',
   '60000000-0000-0000-0000-000000000002',
   '40000000-0000-0000-0000-000000000001',
   'POL-2024-PRI-001',
   'Basic',
   '2024-01-01',
   '2024-12-31',
   true);

-- ---------------------------------------------------------------------------
-- CLAIMS
-- ---------------------------------------------------------------------------

INSERT INTO claims (id, patient_id, appointment_id, company_id, amount_claimed, status, submitted_at) VALUES
  ('b0000000-0000-0000-0000-000000000001',
   '60000000-0000-0000-0000-000000000002',
   '70000000-0000-0000-0000-000000000002',
   '40000000-0000-0000-0000-000000000001',
   1500.00,
   'submitted',
   now() - INTERVAL '3 days');

-- ---------------------------------------------------------------------------
-- JOURNEY STATES
-- ---------------------------------------------------------------------------

INSERT INTO journey_states (id, patient_id, current_phase, agent_context) VALUES
  ('c0000000-0000-0000-0000-000000000001',
   '60000000-0000-0000-0000-000000000001',
   'appointment_scheduling',
   '{"last_symptoms": ["headache", "fever"], "urgency": "medium"}'::jsonb),
  ('c0000000-0000-0000-0000-000000000002',
   '60000000-0000-0000-0000-000000000002',
   'medication_monitoring',
   '{"active_medications": ["Vitamin D3"]}'::jsonb);

-- ---------------------------------------------------------------------------
-- NOTIFICATIONS
-- ---------------------------------------------------------------------------

INSERT INTO notifications (user_id, title, message, is_read) VALUES
  ('00000000-0000-0000-0000-000000000007',
   'Appointment Confirmed',
   'Your appointment with Dr. A. Smith on ' || to_char(now() + INTERVAL '2 days', 'DD MMM YYYY') || ' has been scheduled.',
   false),
  ('00000000-0000-0000-0000-000000000008',
   'Medication Reminder',
   'Time to take your Vitamin D3 1000IU.',
   false),
  ('00000000-0000-0000-0000-000000000008',
   'Claim Submitted',
   'Your insurance claim of ₹1500.00 has been submitted to SecureHealth Insurance.',
   true);
