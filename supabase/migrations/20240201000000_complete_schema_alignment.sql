-- =============================================================================
-- THE CURE – Complete Schema Alignment & Extensions
-- Preserves all existing data while aligning live Postgres with backend models
-- and adding doctor availability, claim documents, predictions, audit logs,
-- symptom analyses, and storage buckets.
-- =============================================================================

-- 1. Patient Profiles
ALTER TABLE patient_profiles ALTER COLUMN full_name DROP NOT NULL;
ALTER TABLE patient_profiles ADD COLUMN IF NOT EXISTS blood_type TEXT;
ALTER TABLE patient_profiles ADD COLUMN IF NOT EXISTS avatar_url TEXT;

-- 2. Hospitals
ALTER TABLE hospitals ADD COLUMN IF NOT EXISTS description TEXT;
ALTER TABLE hospitals ADD COLUMN IF NOT EXISTS departments TEXT[] DEFAULT '{}';
ALTER TABLE hospitals ADD COLUMN IF NOT EXISTS facilities TEXT[] DEFAULT '{}';
ALTER TABLE hospitals ADD COLUMN IF NOT EXISTS operating_hours JSONB DEFAULT '{}'::jsonb;
ALTER TABLE hospitals ADD COLUMN IF NOT EXISTS logo_url TEXT;

-- 3. Hospital Staff & Insurance Staff
ALTER TABLE hospital_staff ADD COLUMN IF NOT EXISTS full_name TEXT;
ALTER TABLE insurance_staff ADD COLUMN IF NOT EXISTS full_name TEXT;

-- 4. Doctors
ALTER TABLE doctors ADD COLUMN IF NOT EXISTS is_available BOOLEAN NOT NULL DEFAULT TRUE;
ALTER TABLE doctors ADD COLUMN IF NOT EXISTS department TEXT;
ALTER TABLE doctors ADD COLUMN IF NOT EXISTS phone TEXT;
ALTER TABLE doctors ADD COLUMN IF NOT EXISTS email TEXT;
ALTER TABLE doctors ADD COLUMN IF NOT EXISTS bio TEXT;
ALTER TABLE doctors ADD COLUMN IF NOT EXISTS avatar_url TEXT;
ALTER TABLE doctors ADD COLUMN IF NOT EXISTS availability_schedule JSONB DEFAULT '{}'::jsonb;

-- 5. Doctor Availability Slots
CREATE TABLE IF NOT EXISTS doctor_availability (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    doctor_id UUID NOT NULL REFERENCES doctors(id) ON DELETE CASCADE,
    day_of_week SMALLINT NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    slot_duration_minutes INTEGER NOT NULL DEFAULT 30,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (doctor_id, day_of_week, start_time)
);
CREATE INDEX IF NOT EXISTS idx_doctor_availability_doctor_id ON doctor_availability(doctor_id);

-- 6. Appointments
DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.table_constraints
        WHERE table_name = 'appointments' AND constraint_name = 'appointments_status_check'
    ) THEN
        ALTER TABLE appointments DROP CONSTRAINT appointments_status_check;
    END IF;
END $$;

ALTER TABLE appointments ADD CONSTRAINT appointments_status_check
    CHECK (status IN ('pending', 'confirmed', 'rejected', 'completed', 'cancelled', 'rescheduled'));

ALTER TABLE appointments ADD COLUMN IF NOT EXISTS rejection_reason TEXT;
ALTER TABLE appointments ADD COLUMN IF NOT EXISTS consultation_summary TEXT;
ALTER TABLE appointments ADD COLUMN IF NOT EXISTS appointment_type TEXT DEFAULT 'in_person';

-- Prevent double-booking active appointments for the same doctor & exact slot
CREATE UNIQUE INDEX IF NOT EXISTS uq_appointments_active_slot
    ON appointments (doctor_id, scheduled_at)
    WHERE doctor_id IS NOT NULL AND scheduled_at IS NOT NULL AND status IN ('pending', 'confirmed');

-- 7. Symptoms & Symptom Analyses
ALTER TABLE symptoms ADD COLUMN IF NOT EXISTS reported_at TIMESTAMPTZ DEFAULT NOW();
ALTER TABLE symptoms ADD COLUMN IF NOT EXISTS severity_score INTEGER;
ALTER TABLE symptoms ADD COLUMN IF NOT EXISTS selected_symptoms TEXT[] DEFAULT '{}';

UPDATE symptoms SET reported_at = created_at WHERE reported_at IS NULL AND created_at IS NOT NULL;

CREATE TABLE IF NOT EXISTS symptom_analyses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    symptom_id UUID UNIQUE NOT NULL REFERENCES symptoms(id) ON DELETE CASCADE,
    agent_assessment TEXT,
    recommended_actions JSONB DEFAULT '[]'::jsonb,
    urgency_level TEXT,
    recommended_specialty TEXT,
    emergency_warning BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_symptom_analyses_symptom_id ON symptom_analyses(symptom_id);

-- 8. Prescriptions
ALTER TABLE prescriptions ALTER COLUMN doctor_id DROP NOT NULL;
ALTER TABLE prescriptions ADD COLUMN IF NOT EXISTS structured_data JSONB;
ALTER TABLE prescriptions ADD COLUMN IF NOT EXISTS verified_at TIMESTAMPTZ;
ALTER TABLE prescriptions ADD COLUMN IF NOT EXISTS verified_by UUID REFERENCES users(id) ON DELETE SET NULL;
ALTER TABLE prescriptions ADD COLUMN IF NOT EXISTS file_path TEXT;
ALTER TABLE prescriptions ADD COLUMN IF NOT EXISTS file_url TEXT;
ALTER TABLE prescriptions ADD COLUMN IF NOT EXISTS file_name TEXT;
ALTER TABLE prescriptions ADD COLUMN IF NOT EXISTS doctor_name TEXT;
ALTER TABLE prescriptions ADD COLUMN IF NOT EXISTS uploaded_by UUID REFERENCES users(id) ON DELETE SET NULL;

-- 9. Medications & Medication Logs
ALTER TABLE medications ADD COLUMN IF NOT EXISTS instructions TEXT;
ALTER TABLE medications ADD COLUMN IF NOT EXISTS morning BOOLEAN DEFAULT FALSE;
ALTER TABLE medications ADD COLUMN IF NOT EXISTS afternoon BOOLEAN DEFAULT FALSE;
ALTER TABLE medications ADD COLUMN IF NOT EXISTS night BOOLEAN DEFAULT FALSE;

ALTER TABLE medication_logs ADD COLUMN IF NOT EXISTS status TEXT DEFAULT 'pending';
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.table_constraints
        WHERE table_name = 'medication_logs' AND constraint_name = 'medication_logs_status_check'
    ) THEN
        ALTER TABLE medication_logs ADD CONSTRAINT medication_logs_status_check
            CHECK (status IN ('pending', 'taken', 'missed', 'skipped'));
    END IF;
END $$;

-- 10. Journey States
ALTER TABLE journey_states ADD COLUMN IF NOT EXISTS agent_context JSONB DEFAULT '{}'::jsonb;
ALTER TABLE journey_states ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ DEFAULT NOW();

-- 11. Insurance Policies & Claims
ALTER TABLE insurance_policies ADD COLUMN IF NOT EXISTS premium_amount NUMERIC(10,2);
ALTER TABLE insurance_policies ADD COLUMN IF NOT EXISTS deductible_amount NUMERIC(10,2);

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM information_schema.table_constraints
        WHERE table_name = 'insurance_claims' AND constraint_name = 'insurance_claims_actual_status_check'
    ) THEN
        ALTER TABLE insurance_claims DROP CONSTRAINT insurance_claims_actual_status_check;
    END IF;
END $$;

ALTER TABLE insurance_claims ADD CONSTRAINT insurance_claims_actual_status_check
    CHECK (actual_status IN ('pending', 'under_review', 'approved', 'rejected', 'additional_info_required', 'paid', 'manual_review'));

ALTER TABLE insurance_claims ADD COLUMN IF NOT EXISTS amount_approved NUMERIC(12,2);
ALTER TABLE insurance_claims ADD COLUMN IF NOT EXISTS review_comments TEXT;
ALTER TABLE insurance_claims ADD COLUMN IF NOT EXISTS prescription_id UUID REFERENCES prescriptions(id) ON DELETE SET NULL;
ALTER TABLE insurance_claims ADD COLUMN IF NOT EXISTS submitted_by UUID REFERENCES users(id) ON DELETE SET NULL;

-- 12. Claim Documents
CREATE TABLE IF NOT EXISTS claim_documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    claim_id UUID NOT NULL REFERENCES insurance_claims(id) ON DELETE CASCADE,
    file_path TEXT NOT NULL,
    file_name TEXT,
    file_type TEXT,
    file_url TEXT,
    ocr_text TEXT,
    ocr_confidence NUMERIC(5,2),
    uploaded_by UUID REFERENCES users(id) ON DELETE SET NULL,
    uploaded_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_claim_documents_claim_id ON claim_documents(claim_id);

-- 13. Claim Predictions
CREATE TABLE IF NOT EXISTS claim_predictions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    claim_id UUID NOT NULL REFERENCES insurance_claims(id) ON DELETE CASCADE,
    predicted_outcome TEXT NOT NULL,
    is_eligible BOOLEAN NOT NULL,
    confidence NUMERIC(5,4),
    risk_level TEXT NOT NULL,
    risk_indicators JSONB DEFAULT '[]'::jsonb,
    contributing_factors JSONB DEFAULT '[]'::jsonb,
    recommended_amount NUMERIC(12,2),
    model_name TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_claim_predictions_claim_id ON claim_predictions(claim_id);

-- 14. Claim Audit Logs
CREATE TABLE IF NOT EXISTS claim_audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    claim_id UUID NOT NULL REFERENCES insurance_claims(id) ON DELETE CASCADE,
    actor_id UUID REFERENCES users(id) ON DELETE SET NULL,
    actor_role TEXT,
    action TEXT NOT NULL,
    previous_status TEXT,
    new_status TEXT,
    comments TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_claim_audit_logs_claim_id ON claim_audit_logs(claim_id);

-- 15. Supabase Storage Buckets
INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
VALUES
    ('prescriptions', 'prescriptions', false, 10485760, ARRAY['image/png', 'image/jpeg', 'image/jpg', 'application/pdf']),
    ('claim-documents', 'claim-documents', false, 10485760, ARRAY['image/png', 'image/jpeg', 'image/jpg', 'application/pdf']),
    ('avatars', 'avatars', true, 5242880, ARRAY['image/png', 'image/jpeg', 'image/jpg', 'image/webp'])
ON CONFLICT (id) DO NOTHING;
