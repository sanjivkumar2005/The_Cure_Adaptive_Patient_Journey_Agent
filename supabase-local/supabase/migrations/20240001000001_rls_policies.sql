-- =============================================================================
-- THE CURE – Row Level Security Policies
-- Migration: 20240001000001_rls_policies.sql
-- =============================================================================
-- NOTE: These policies use the custom `users` table with JWT claims.
--       The backend sets the user id in the JWT `sub` claim.
--       We use a helper function to extract the current user's id and role.
-- =============================================================================

-- ---------------------------------------------------------------------------
-- HELPER FUNCTIONS
-- ---------------------------------------------------------------------------

CREATE OR REPLACE FUNCTION current_user_id()
RETURNS UUID
LANGUAGE sql STABLE
AS $$
  SELECT id FROM users WHERE id::text = current_setting('request.jwt.claims', true)::json->>'sub'
  LIMIT 1;
$$;

CREATE OR REPLACE FUNCTION current_user_role()
RETURNS user_role
LANGUAGE sql STABLE
AS $$
  SELECT role FROM users WHERE id::text = current_setting('request.jwt.claims', true)::json->>'sub'
  LIMIT 1;
$$;

-- ---------------------------------------------------------------------------
-- ENABLE RLS ON ALL TABLES
-- ---------------------------------------------------------------------------

ALTER TABLE users                ENABLE ROW LEVEL SECURITY;
ALTER TABLE patient_profiles     ENABLE ROW LEVEL SECURITY;
ALTER TABLE hospitals            ENABLE ROW LEVEL SECURITY;
ALTER TABLE hospital_staff       ENABLE ROW LEVEL SECURITY;
ALTER TABLE doctors              ENABLE ROW LEVEL SECURITY;
ALTER TABLE appointments         ENABLE ROW LEVEL SECURITY;
ALTER TABLE symptoms             ENABLE ROW LEVEL SECURITY;
ALTER TABLE symptom_analysis     ENABLE ROW LEVEL SECURITY;
ALTER TABLE prescriptions        ENABLE ROW LEVEL SECURITY;
ALTER TABLE medications          ENABLE ROW LEVEL SECURITY;
ALTER TABLE medication_schedules ENABLE ROW LEVEL SECURITY;
ALTER TABLE medication_adherence ENABLE ROW LEVEL SECURITY;
ALTER TABLE insurance_companies  ENABLE ROW LEVEL SECURITY;
ALTER TABLE insurance_staff      ENABLE ROW LEVEL SECURITY;
ALTER TABLE patient_insurance    ENABLE ROW LEVEL SECURITY;
ALTER TABLE claims               ENABLE ROW LEVEL SECURITY;
ALTER TABLE claim_documents      ENABLE ROW LEVEL SECURITY;
ALTER TABLE journey_states       ENABLE ROW LEVEL SECURITY;
ALTER TABLE notifications        ENABLE ROW LEVEL SECURITY;

-- ---------------------------------------------------------------------------
-- SERVICE ROLE BYPASS (backend uses postgres / service_role)
-- ---------------------------------------------------------------------------
-- Supabase's service_role key bypasses RLS automatically.
-- For custom `postgres` role used by our backend, we grant full access.

-- ---------------------------------------------------------------------------
-- USERS TABLE
-- ---------------------------------------------------------------------------

CREATE POLICY "users: view own record"
  ON users FOR SELECT
  USING (id = current_user_id());

CREATE POLICY "users: admin view all"
  ON users FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- PATIENT PROFILES
-- ---------------------------------------------------------------------------

CREATE POLICY "patient_profiles: patient owns their own"
  ON patient_profiles FOR ALL
  USING (user_id = current_user_id());

CREATE POLICY "patient_profiles: doctors can read assigned"
  ON patient_profiles FOR SELECT
  USING (
    current_user_role() IN ('doctor', 'hospital_staff')
  );

CREATE POLICY "patient_profiles: admin full access"
  ON patient_profiles FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- HOSPITALS
-- ---------------------------------------------------------------------------

CREATE POLICY "hospitals: all authenticated users can read"
  ON hospitals FOR SELECT
  USING (current_user_id() IS NOT NULL);

CREATE POLICY "hospitals: admin full access"
  ON hospitals FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- HOSPITAL STAFF
-- ---------------------------------------------------------------------------

CREATE POLICY "hospital_staff: own record"
  ON hospital_staff FOR SELECT
  USING (user_id = current_user_id());

CREATE POLICY "hospital_staff: same hospital"
  ON hospital_staff FOR SELECT
  USING (
    hospital_id IN (
      SELECT hospital_id FROM hospital_staff WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "hospital_staff: admin full access"
  ON hospital_staff FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- DOCTORS
-- ---------------------------------------------------------------------------

CREATE POLICY "doctors: readable by authenticated users"
  ON doctors FOR SELECT
  USING (current_user_id() IS NOT NULL);

CREATE POLICY "doctors: doctor manages own record"
  ON doctors FOR UPDATE
  USING (user_id = current_user_id());

CREATE POLICY "doctors: admin full access"
  ON doctors FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- APPOINTMENTS
-- ---------------------------------------------------------------------------

CREATE POLICY "appointments: patient sees own"
  ON appointments FOR SELECT
  USING (
    patient_id IN (
      SELECT id FROM patient_profiles WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "appointments: patient creates own"
  ON appointments FOR INSERT
  WITH CHECK (
    patient_id IN (
      SELECT id FROM patient_profiles WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "appointments: doctor sees assigned"
  ON appointments FOR SELECT
  USING (
    doctor_id IN (
      SELECT id FROM doctors WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "appointments: doctor updates assigned"
  ON appointments FOR UPDATE
  USING (
    doctor_id IN (
      SELECT id FROM doctors WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "appointments: hospital staff sees hospital appointments"
  ON appointments FOR SELECT
  USING (
    hospital_id IN (
      SELECT hospital_id FROM hospital_staff WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "appointments: admin full access"
  ON appointments FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- SYMPTOMS
-- ---------------------------------------------------------------------------

CREATE POLICY "symptoms: patient owns their own"
  ON symptoms FOR ALL
  USING (
    patient_id IN (
      SELECT id FROM patient_profiles WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "symptoms: doctor/staff can read"
  ON symptoms FOR SELECT
  USING (current_user_role() IN ('doctor', 'hospital_staff'));

CREATE POLICY "symptoms: admin full access"
  ON symptoms FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- SYMPTOM ANALYSIS
-- ---------------------------------------------------------------------------

CREATE POLICY "symptom_analysis: patient can read own"
  ON symptom_analysis FOR SELECT
  USING (
    symptom_id IN (
      SELECT s.id FROM symptoms s
      JOIN patient_profiles pp ON s.patient_id = pp.id
      WHERE pp.user_id = current_user_id()
    )
  );

CREATE POLICY "symptom_analysis: doctor/staff can read"
  ON symptom_analysis FOR SELECT
  USING (current_user_role() IN ('doctor', 'hospital_staff'));

CREATE POLICY "symptom_analysis: admin full access"
  ON symptom_analysis FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- PRESCRIPTIONS
-- ---------------------------------------------------------------------------

CREATE POLICY "prescriptions: patient reads own"
  ON prescriptions FOR SELECT
  USING (
    patient_id IN (
      SELECT id FROM patient_profiles WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "prescriptions: doctor manages own"
  ON prescriptions FOR ALL
  USING (
    doctor_id IN (
      SELECT id FROM doctors WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "prescriptions: hospital staff reads"
  ON prescriptions FOR SELECT
  USING (current_user_role() = 'hospital_staff');

CREATE POLICY "prescriptions: admin full access"
  ON prescriptions FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- MEDICATIONS (reference data — readable by all authenticated)
-- ---------------------------------------------------------------------------

CREATE POLICY "medications: readable by authenticated"
  ON medications FOR SELECT
  USING (current_user_id() IS NOT NULL);

CREATE POLICY "medications: admin manages"
  ON medications FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- MEDICATION SCHEDULES
-- ---------------------------------------------------------------------------

CREATE POLICY "medication_schedules: patient owns"
  ON medication_schedules FOR ALL
  USING (
    patient_id IN (
      SELECT id FROM patient_profiles WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "medication_schedules: doctor reads"
  ON medication_schedules FOR SELECT
  USING (current_user_role() = 'doctor');

CREATE POLICY "medication_schedules: admin full access"
  ON medication_schedules FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- MEDICATION ADHERENCE
-- ---------------------------------------------------------------------------

CREATE POLICY "medication_adherence: patient owns"
  ON medication_adherence FOR ALL
  USING (
    schedule_id IN (
      SELECT ms.id FROM medication_schedules ms
      JOIN patient_profiles pp ON ms.patient_id = pp.id
      WHERE pp.user_id = current_user_id()
    )
  );

CREATE POLICY "medication_adherence: doctor reads"
  ON medication_adherence FOR SELECT
  USING (current_user_role() = 'doctor');

CREATE POLICY "medication_adherence: admin full access"
  ON medication_adherence FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- INSURANCE COMPANIES
-- ---------------------------------------------------------------------------

CREATE POLICY "insurance_companies: readable by authenticated"
  ON insurance_companies FOR SELECT
  USING (current_user_id() IS NOT NULL);

CREATE POLICY "insurance_companies: admin manages"
  ON insurance_companies FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- INSURANCE STAFF
-- ---------------------------------------------------------------------------

CREATE POLICY "insurance_staff: own record"
  ON insurance_staff FOR SELECT
  USING (user_id = current_user_id());

CREATE POLICY "insurance_staff: same company"
  ON insurance_staff FOR SELECT
  USING (
    company_id IN (
      SELECT company_id FROM insurance_staff WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "insurance_staff: admin full access"
  ON insurance_staff FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- PATIENT INSURANCE
-- ---------------------------------------------------------------------------

CREATE POLICY "patient_insurance: patient sees own"
  ON patient_insurance FOR SELECT
  USING (
    patient_id IN (
      SELECT id FROM patient_profiles WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "patient_insurance: insurance staff sees company policies"
  ON patient_insurance FOR SELECT
  USING (
    company_id IN (
      SELECT company_id FROM insurance_staff WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "patient_insurance: admin full access"
  ON patient_insurance FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- CLAIMS
-- ---------------------------------------------------------------------------

CREATE POLICY "claims: patient sees own"
  ON claims FOR SELECT
  USING (
    patient_id IN (
      SELECT id FROM patient_profiles WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "claims: patient submits own"
  ON claims FOR INSERT
  WITH CHECK (
    patient_id IN (
      SELECT id FROM patient_profiles WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "claims: insurance staff sees company claims"
  ON claims FOR SELECT
  USING (
    company_id IN (
      SELECT company_id FROM insurance_staff WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "claims: insurance staff updates company claims"
  ON claims FOR UPDATE
  USING (
    company_id IN (
      SELECT company_id FROM insurance_staff WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "claims: admin full access"
  ON claims FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- CLAIM DOCUMENTS
-- ---------------------------------------------------------------------------

CREATE POLICY "claim_documents: patient sees own claim docs"
  ON claim_documents FOR SELECT
  USING (
    claim_id IN (
      SELECT c.id FROM claims c
      JOIN patient_profiles pp ON c.patient_id = pp.id
      WHERE pp.user_id = current_user_id()
    )
  );

CREATE POLICY "claim_documents: patient uploads to own claim"
  ON claim_documents FOR INSERT
  WITH CHECK (
    claim_id IN (
      SELECT c.id FROM claims c
      JOIN patient_profiles pp ON c.patient_id = pp.id
      WHERE pp.user_id = current_user_id()
    )
  );

CREATE POLICY "claim_documents: insurance staff sees company claim docs"
  ON claim_documents FOR SELECT
  USING (
    claim_id IN (
      SELECT c.id FROM claims c
      WHERE c.company_id IN (
        SELECT company_id FROM insurance_staff WHERE user_id = current_user_id()
      )
    )
  );

CREATE POLICY "claim_documents: admin full access"
  ON claim_documents FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- JOURNEY STATES
-- ---------------------------------------------------------------------------

CREATE POLICY "journey_states: patient owns"
  ON journey_states FOR ALL
  USING (
    patient_id IN (
      SELECT id FROM patient_profiles WHERE user_id = current_user_id()
    )
  );

CREATE POLICY "journey_states: doctor/staff reads"
  ON journey_states FOR SELECT
  USING (current_user_role() IN ('doctor', 'hospital_staff'));

CREATE POLICY "journey_states: admin full access"
  ON journey_states FOR ALL
  USING (current_user_role() = 'admin');

-- ---------------------------------------------------------------------------
-- NOTIFICATIONS
-- ---------------------------------------------------------------------------

CREATE POLICY "notifications: user sees own"
  ON notifications FOR ALL
  USING (user_id = current_user_id());

CREATE POLICY "notifications: admin full access"
  ON notifications FOR ALL
  USING (current_user_role() = 'admin');
