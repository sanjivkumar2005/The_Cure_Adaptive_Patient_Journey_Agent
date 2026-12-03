-- =============================================================================
-- THE CURE – Initial Schema
-- Migration: 20240001000000_initial_schema.sql
-- =============================================================================

-- ---------------------------------------------------------------------------
-- ENUMS
-- ---------------------------------------------------------------------------

CREATE TYPE user_role AS ENUM (
  'patient',
  'hospital_staff',
  'insurance_staff',
  'doctor',
  'admin'
);

CREATE TYPE appointment_status AS ENUM (
  'pending',
  'confirmed',
  'cancelled',
  'completed'
);

CREATE TYPE claim_status AS ENUM (
  'submitted',
  'under_review',
  'approved',
  'rejected',
  'paid'
);

CREATE TYPE journey_phase AS ENUM (
  'symptom_reporting',
  'appointment_scheduling',
  'prescription_processing',
  'medication_monitoring',
  'insurance_coordination',
  'completed'
);

-- ---------------------------------------------------------------------------
-- USERS
-- ---------------------------------------------------------------------------

CREATE TABLE users (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email         TEXT NOT NULL UNIQUE,
  role          user_role NOT NULL,
  password_hash TEXT NOT NULL,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- PATIENT PROFILES
-- ---------------------------------------------------------------------------

CREATE TABLE patient_profiles (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  full_name     TEXT NOT NULL,
  date_of_birth DATE,
  gender        TEXT,
  phone         TEXT,
  address       TEXT,
  blood_type    TEXT,
  allergies     TEXT[] DEFAULT '{}',
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- HOSPITALS
-- ---------------------------------------------------------------------------

CREATE TABLE hospitals (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name                TEXT NOT NULL,
  registration_number TEXT UNIQUE,
  address             TEXT,
  phone               TEXT,
  email               TEXT,
  created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- HOSPITAL STAFF
-- ---------------------------------------------------------------------------

CREATE TABLE hospital_staff (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  hospital_id UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
  department  TEXT,
  job_title   TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- DOCTORS
-- ---------------------------------------------------------------------------

CREATE TABLE doctors (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  hospital_id     UUID NOT NULL REFERENCES hospitals(id) ON DELETE CASCADE,
  specialisation  TEXT NOT NULL,
  license_number  TEXT UNIQUE,
  is_available    BOOLEAN NOT NULL DEFAULT true,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- APPOINTMENTS
-- ---------------------------------------------------------------------------

CREATE TABLE appointments (
  id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  patient_id   UUID NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
  doctor_id    UUID NOT NULL REFERENCES doctors(id),
  hospital_id  UUID NOT NULL REFERENCES hospitals(id),
  scheduled_at TIMESTAMPTZ NOT NULL,
  status       appointment_status NOT NULL DEFAULT 'pending',
  reason       TEXT,
  notes        TEXT,
  created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- SYMPTOMS
-- ---------------------------------------------------------------------------

CREATE TABLE symptoms (
  id               UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  patient_id       UUID NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
  description      TEXT NOT NULL,
  severity         SMALLINT CHECK (severity BETWEEN 1 AND 10),
  reported_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
  voice_input_used BOOLEAN NOT NULL DEFAULT false,
  language_used    TEXT DEFAULT 'en_IN'
);

-- ---------------------------------------------------------------------------
-- SYMPTOM ANALYSIS
-- ---------------------------------------------------------------------------

CREATE TABLE symptom_analysis (
  id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  symptom_id           UUID NOT NULL REFERENCES symptoms(id) ON DELETE CASCADE,
  agent_assessment     TEXT,
  recommended_actions  JSONB DEFAULT '[]',
  urgency_level        TEXT,
  created_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- PRESCRIPTIONS
-- ---------------------------------------------------------------------------

CREATE TABLE prescriptions (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  appointment_id  UUID REFERENCES appointments(id),
  doctor_id       UUID NOT NULL REFERENCES doctors(id),
  patient_id      UUID NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
  raw_ocr_text    TEXT,
  structured_data JSONB DEFAULT '{}',
  confidence_score FLOAT,
  is_verified     BOOLEAN NOT NULL DEFAULT false,
  verified_at     TIMESTAMPTZ,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- MEDICATIONS
-- ---------------------------------------------------------------------------

CREATE TABLE medications (
  id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name         TEXT NOT NULL,
  description  TEXT,
  dosage_form  TEXT
);

-- ---------------------------------------------------------------------------
-- MEDICATION SCHEDULES
-- ---------------------------------------------------------------------------

CREATE TABLE medication_schedules (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  prescription_id UUID REFERENCES prescriptions(id),
  patient_id      UUID NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
  medication_name TEXT NOT NULL,
  dosage          TEXT NOT NULL,
  frequency       TEXT NOT NULL,
  start_date      DATE NOT NULL,
  end_date        DATE,
  is_active       BOOLEAN NOT NULL DEFAULT true,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- MEDICATION ADHERENCE
-- ---------------------------------------------------------------------------

CREATE TABLE medication_adherence (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  schedule_id UUID NOT NULL REFERENCES medication_schedules(id) ON DELETE CASCADE,
  taken_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  was_taken   BOOLEAN NOT NULL,
  notes       TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- INSURANCE COMPANIES
-- ---------------------------------------------------------------------------

CREATE TABLE insurance_companies (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name                TEXT NOT NULL,
  registration_number TEXT UNIQUE,
  contact_email       TEXT,
  contact_phone       TEXT,
  created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- INSURANCE STAFF
-- ---------------------------------------------------------------------------

CREATE TABLE insurance_staff (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  company_id UUID NOT NULL REFERENCES insurance_companies(id) ON DELETE CASCADE,
  job_title  TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- PATIENT INSURANCE
-- ---------------------------------------------------------------------------

CREATE TABLE patient_insurance (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  patient_id    UUID NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
  company_id    UUID NOT NULL REFERENCES insurance_companies(id),
  policy_number TEXT NOT NULL,
  coverage_type TEXT,
  valid_from    DATE NOT NULL,
  valid_until   DATE,
  is_active     BOOLEAN NOT NULL DEFAULT true,
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- CLAIMS
-- ---------------------------------------------------------------------------

CREATE TABLE claims (
  id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  patient_id      UUID NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
  appointment_id  UUID REFERENCES appointments(id),
  company_id      UUID NOT NULL REFERENCES insurance_companies(id),
  amount_claimed  NUMERIC(10, 2),
  amount_approved NUMERIC(10, 2),
  status          claim_status NOT NULL DEFAULT 'submitted',
  submitted_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
  resolved_at     TIMESTAMPTZ,
  created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- CLAIM DOCUMENTS
-- ---------------------------------------------------------------------------

CREATE TABLE claim_documents (
  id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  claim_id    UUID NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
  file_path   TEXT NOT NULL,
  file_type   TEXT,
  ocr_text    TEXT,
  uploaded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- JOURNEY STATES
-- ---------------------------------------------------------------------------

CREATE TABLE journey_states (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  patient_id    UUID NOT NULL REFERENCES patient_profiles(id) ON DELETE CASCADE,
  current_phase journey_phase NOT NULL DEFAULT 'symptom_reporting',
  agent_context JSONB DEFAULT '{}',
  last_updated  TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- NOTIFICATIONS
-- ---------------------------------------------------------------------------

CREATE TABLE notifications (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title      TEXT NOT NULL,
  message    TEXT NOT NULL,
  is_read    BOOLEAN NOT NULL DEFAULT false,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------------
-- INDEXES
-- ---------------------------------------------------------------------------

CREATE INDEX idx_patient_profiles_user_id ON patient_profiles(user_id);
CREATE INDEX idx_hospital_staff_hospital_id ON hospital_staff(hospital_id);
CREATE INDEX idx_hospital_staff_user_id ON hospital_staff(user_id);
CREATE INDEX idx_doctors_hospital_id ON doctors(hospital_id);
CREATE INDEX idx_doctors_user_id ON doctors(user_id);
CREATE INDEX idx_appointments_patient_id ON appointments(patient_id);
CREATE INDEX idx_appointments_doctor_id ON appointments(doctor_id);
CREATE INDEX idx_appointments_status ON appointments(status);
CREATE INDEX idx_symptoms_patient_id ON symptoms(patient_id);
CREATE INDEX idx_prescriptions_patient_id ON prescriptions(patient_id);
CREATE INDEX idx_medication_schedules_patient_id ON medication_schedules(patient_id);
CREATE INDEX idx_medication_adherence_schedule_id ON medication_adherence(schedule_id);
CREATE INDEX idx_insurance_staff_company_id ON insurance_staff(company_id);
CREATE INDEX idx_patient_insurance_patient_id ON patient_insurance(patient_id);
CREATE INDEX idx_claims_patient_id ON claims(patient_id);
CREATE INDEX idx_claims_company_id ON claims(company_id);
CREATE INDEX idx_claims_status ON claims(status);
CREATE INDEX idx_journey_states_patient_id ON journey_states(patient_id);
CREATE INDEX idx_notifications_user_id ON notifications(user_id);
CREATE INDEX idx_notifications_is_read ON notifications(is_read);
