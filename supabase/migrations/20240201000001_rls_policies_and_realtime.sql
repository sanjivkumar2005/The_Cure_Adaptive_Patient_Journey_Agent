-- =============================================================================
-- THE CURE – Comprehensive RLS Policies & Supabase Realtime Configuration
-- =============================================================================

CREATE OR REPLACE FUNCTION public.cure_current_user_id()
RETURNS UUID
LANGUAGE sql STABLE
AS $$
  SELECT COALESCE(
    auth.uid(),
    NULLIF(current_setting('request.jwt.claims', true)::json->>'sub', '')::uuid
  );
$$;

CREATE OR REPLACE FUNCTION public.cure_current_user_role()
RETURNS TEXT
LANGUAGE sql STABLE
AS $$
  SELECT role FROM public.users WHERE id = public.cure_current_user_id() LIMIT 1;
$$;

-- Enable RLS on newly created tables
ALTER TABLE doctor_availability ENABLE ROW LEVEL SECURITY;
ALTER TABLE symptom_analyses ENABLE ROW LEVEL SECURITY;
ALTER TABLE claim_documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE claim_predictions ENABLE ROW LEVEL SECURITY;
ALTER TABLE claim_audit_logs ENABLE ROW LEVEL SECURITY;

-- Drop existing policies safely before recreating
DO $$
DECLARE
    pol RECORD;
BEGIN
    FOR pol IN
        SELECT schemaname, tablename, policyname
        FROM pg_policies
        WHERE schemaname = 'public'
    LOOP
        EXECUTE format('DROP POLICY IF EXISTS %I ON %I.%I', pol.policyname, pol.schemaname, pol.tablename);
    END LOOP;
END $$;

-- USERS
CREATE POLICY "users_view_own" ON users FOR SELECT USING (id = public.cure_current_user_id());
CREATE POLICY "users_admin_all" ON users FOR ALL USING (public.cure_current_user_role() = 'admin');

-- PATIENT PROFILES
CREATE POLICY "patient_profiles_own" ON patient_profiles FOR ALL
    USING (user_id = public.cure_current_user_id())
    WITH CHECK (user_id = public.cure_current_user_id());
CREATE POLICY "patient_profiles_hospital_read" ON patient_profiles FOR SELECT
    USING (
        public.cure_current_user_role() IN ('hospital_staff', 'doctor')
        AND user_id IN (
            SELECT a.patient_id FROM appointments a
            WHERE a.hospital_id IN (
                SELECT hospital_id FROM hospital_staff WHERE user_id = public.cure_current_user_id()
                UNION
                SELECT hospital_id FROM doctors WHERE user_id = public.cure_current_user_id()
            )
        )
    );
CREATE POLICY "patient_profiles_insurance_read" ON patient_profiles FOR SELECT
    USING (
        public.cure_current_user_role() = 'insurance_staff'
        AND user_id IN (
            SELECT ic.patient_id FROM insurance_claims ic
            WHERE ic.company_id IN (
                SELECT company_id FROM insurance_staff WHERE user_id = public.cure_current_user_id()
            )
        )
    );

-- HOSPITALS
CREATE POLICY "hospitals_public_read" ON hospitals FOR SELECT USING (true);
CREATE POLICY "hospitals_staff_update" ON hospitals FOR UPDATE
    USING (id IN (SELECT hospital_id FROM hospital_staff WHERE user_id = public.cure_current_user_id()));

-- HOSPITAL STAFF
CREATE POLICY "hospital_staff_own" ON hospital_staff FOR SELECT USING (user_id = public.cure_current_user_id());

-- DOCTORS
CREATE POLICY "doctors_read_all" ON doctors FOR SELECT USING (true);
CREATE POLICY "doctors_hospital_manage" ON doctors FOR ALL
    USING (hospital_id IN (SELECT hospital_id FROM hospital_staff WHERE user_id = public.cure_current_user_id()))
    WITH CHECK (hospital_id IN (SELECT hospital_id FROM hospital_staff WHERE user_id = public.cure_current_user_id()));

-- DOCTOR AVAILABILITY
CREATE POLICY "doctor_availability_read" ON doctor_availability FOR SELECT USING (true);
CREATE POLICY "doctor_availability_hospital_manage" ON doctor_availability FOR ALL
    USING (
        doctor_id IN (
            SELECT d.id FROM doctors d
            WHERE d.hospital_id IN (SELECT hospital_id FROM hospital_staff WHERE user_id = public.cure_current_user_id())
        )
    );

-- APPOINTMENTS
CREATE POLICY "appointments_patient_own" ON appointments FOR ALL
    USING (patient_id = public.cure_current_user_id())
    WITH CHECK (patient_id = public.cure_current_user_id());
CREATE POLICY "appointments_hospital_manage" ON appointments FOR ALL
    USING (
        hospital_id IN (
            SELECT hospital_id FROM hospital_staff WHERE user_id = public.cure_current_user_id()
            UNION
            SELECT hospital_id FROM doctors WHERE user_id = public.cure_current_user_id()
        )
    );

-- SYMPTOMS & ANALYSES
CREATE POLICY "symptoms_patient_own" ON symptoms FOR ALL
    USING (patient_id = public.cure_current_user_id())
    WITH CHECK (patient_id = public.cure_current_user_id());
CREATE POLICY "symptom_analyses_patient_own" ON symptom_analyses FOR SELECT
    USING (symptom_id IN (SELECT id FROM symptoms WHERE patient_id = public.cure_current_user_id()));

-- PRESCRIPTIONS & MEDICINES
CREATE POLICY "prescriptions_patient_own" ON prescriptions FOR ALL
    USING (patient_id = public.cure_current_user_id())
    WITH CHECK (patient_id = public.cure_current_user_id());
CREATE POLICY "prescriptions_hospital_manage" ON prescriptions FOR ALL
    USING (
        hospital_id IN (
            SELECT hospital_id FROM hospital_staff WHERE user_id = public.cure_current_user_id()
            UNION
            SELECT hospital_id FROM doctors WHERE user_id = public.cure_current_user_id()
        )
    );
CREATE POLICY "prescription_medicines_access" ON prescription_medicines FOR ALL
    USING (
        prescription_id IN (
            SELECT id FROM prescriptions WHERE patient_id = public.cure_current_user_id()
            OR hospital_id IN (
                SELECT hospital_id FROM hospital_staff WHERE user_id = public.cure_current_user_id()
            )
        )
    );

-- MEDICATIONS & LOGS
CREATE POLICY "medications_patient_own" ON medications FOR ALL
    USING (patient_id = public.cure_current_user_id())
    WITH CHECK (patient_id = public.cure_current_user_id());
CREATE POLICY "medication_logs_patient_own" ON medication_logs FOR ALL
    USING (patient_id = public.cure_current_user_id())
    WITH CHECK (patient_id = public.cure_current_user_id());

-- INSURANCE COMPANIES, STAFF, POLICIES, CLAIMS
CREATE POLICY "insurance_companies_read" ON insurance_companies FOR SELECT USING (true);
CREATE POLICY "insurance_staff_own" ON insurance_staff FOR SELECT USING (user_id = public.cure_current_user_id());

CREATE POLICY "insurance_policies_patient" ON insurance_policies FOR SELECT USING (patient_id = public.cure_current_user_id());
CREATE POLICY "insurance_policies_company" ON insurance_policies FOR SELECT
    USING (company_id IN (SELECT company_id FROM insurance_staff WHERE user_id = public.cure_current_user_id()));

CREATE POLICY "insurance_claims_patient" ON insurance_claims FOR ALL
    USING (patient_id = public.cure_current_user_id())
    WITH CHECK (patient_id = public.cure_current_user_id());
CREATE POLICY "insurance_claims_hospital" ON insurance_claims FOR ALL
    USING (hospital_id IN (SELECT hospital_id FROM hospital_staff WHERE user_id = public.cure_current_user_id()));
CREATE POLICY "insurance_claims_company" ON insurance_claims FOR ALL
    USING (company_id IN (SELECT company_id FROM insurance_staff WHERE user_id = public.cure_current_user_id()));

CREATE POLICY "claim_documents_access" ON claim_documents FOR ALL
    USING (
        claim_id IN (
            SELECT id FROM insurance_claims WHERE patient_id = public.cure_current_user_id()
            OR hospital_id IN (SELECT hospital_id FROM hospital_staff WHERE user_id = public.cure_current_user_id())
            OR company_id IN (SELECT company_id FROM insurance_staff WHERE user_id = public.cure_current_user_id())
        )
    );

CREATE POLICY "claim_predictions_access" ON claim_predictions FOR SELECT
    USING (
        claim_id IN (
            SELECT id FROM insurance_claims WHERE patient_id = public.cure_current_user_id()
            OR hospital_id IN (SELECT hospital_id FROM hospital_staff WHERE user_id = public.cure_current_user_id())
            OR company_id IN (SELECT company_id FROM insurance_staff WHERE user_id = public.cure_current_user_id())
        )
    );

CREATE POLICY "claim_audit_logs_access" ON claim_audit_logs FOR SELECT
    USING (
        claim_id IN (
            SELECT id FROM insurance_claims WHERE patient_id = public.cure_current_user_id()
            OR hospital_id IN (SELECT hospital_id FROM hospital_staff WHERE user_id = public.cure_current_user_id())
            OR company_id IN (SELECT company_id FROM insurance_staff WHERE user_id = public.cure_current_user_id())
        )
    );

-- JOURNEY & NOTIFICATIONS
CREATE POLICY "journey_states_own" ON journey_states FOR ALL
    USING (patient_id = public.cure_current_user_id())
    WITH CHECK (patient_id = public.cure_current_user_id());
CREATE POLICY "notifications_own" ON notifications FOR ALL
    USING (user_id = public.cure_current_user_id())
    WITH CHECK (user_id = public.cure_current_user_id());

-- Enable Supabase Realtime on core collaborative tables
DO $$
DECLARE
    tbl TEXT;
BEGIN
    FOREACH tbl IN ARRAY ARRAY[
        'appointments',
        'doctors',
        'insurance_claims',
        'prescriptions',
        'notifications',
        'medications'
    ]
    LOOP
        IF NOT EXISTS (
            SELECT 1 FROM pg_publication_tables
            WHERE pubname = 'supabase_realtime' AND schemaname = 'public' AND tablename = tbl
        ) THEN
            EXECUTE format('ALTER PUBLICATION supabase_realtime ADD TABLE public.%I', tbl);
        END IF;
    END LOOP;
END $$;
