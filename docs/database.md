# THE CURE – Database

## Overview

The database is PostgreSQL 16 (Supabase local, port 54322). The schema is defined in `supabase-local/supabase/migrations/20240001000000_initial_schema.sql` and mirrored by SQLAlchemy ORM models in `backend/app/models/`.

The migration creates **19 tables** (verified by `SELECT-String … -Pattern 'CREATE TABLE'` against the migration file).

## Tenant Isolation Columns

Multi-tenant isolation is enforced by the backend query layer, not by RLS (the backend connects as `postgres`). Two tenant-scoping columns are present across the schema:

- **`hospital_id`** on `appointments`, `doctors`, `hospital_staff` — all hospital-scoped queries filter by the authenticated user's resolved `hospital_id`.
- **`company_id`** on `claims`, `patient_insurance`, `insurance_staff` — all insurance-scoped queries filter by the authenticated user's resolved `company_id`.

Neither value is ever trusted from request parameters; both are derived from the caller's staff/doctor row (see `require_hospital_context` / `require_insurance_context` in `app/dependencies.py`).

## Entity–Relationship Summary

```
users ──────────────────────┬── patient_profiles
  │                         ├── hospital_staff ── hospitals
  │                         ├── doctors        ── hospitals
  │                         ├── insurance_staff── insurance_companies
  │                         └── notifications

patient_profiles ───────────┬── appointments ── doctors, hospitals
  │                         ├── symptoms ── symptom_analysis
  │                         ├── prescriptions ── appointments, doctors
  │                         ├── medication_schedules ── prescriptions
  │                         │       └── medication_adherence
  │                         ├── patient_insurance ── insurance_companies
  │                         ├── claims ── appointments, insurance_companies
  │                         │       └── claim_documents
  │                         └── journey_states
```

## Table Reference

### `users`
Core identity table. `role` is one of `patient`, `hospital_staff`, `insurance_staff`, `doctor`, `admin`. All tokens encode `users.id` in the `sub` claim.

### `patient_profiles`
Demographic data for patients: `full_name`, `date_of_birth`, `gender`, `phone`, `address`, `blood_type`, `allergies` (array). One profile per `user_id`.

### `hospitals`
Organisation record for a hospital: `name`, `registration_number` (unique), `address`, `phone`, `email`. Created or resolved at staff/doctor registration via `registration_number`.

### `hospital_staff`
Links a `hospital_staff`-role user to a hospital. Carries `department` and `job_title`. **Tenant column: `hospital_id`** — drives `require_hospital_context`.

### `doctors`
Links a `doctor`-role user to a hospital. Carries `specialisation`, `license_number`, `is_available`. **Tenant column: `hospital_id`** — also drives `require_hospital_context` for doctor-role callers.

### `appointments`
Core scheduling record. References `patient_profiles.id` (not `users.id`), `doctors.id`, and `hospitals.id`. `status` enum: `pending | confirmed | cancelled | completed`. **Tenant column: `hospital_id`** — hospital routes filter appointments by this column. Prescriptions reach a hospital through `Prescription.appointment_id → Appointment.hospital_id`.

### `symptoms`
Patient-submitted symptom descriptions with `severity` (1–10), `reported_at`, `voice_input_used`, and `language_used`. Linked to `patient_profiles`.

### `symptom_analysis`
AI-generated assessment for a symptom: `agent_assessment` (text), `recommended_actions` (JSONB array), `urgency_level`. One-to-one with `symptoms`.

### `prescriptions`
Prescription record created after an appointment. Stores `raw_ocr_text` and `structured_data` (JSONB) from OCR processing. `is_verified` / `verified_at` track the doctor verification workflow. No direct `hospital_id` — hospital scoping goes through the linked `appointment`.

### `medications`
Reference catalogue of medications: `name`, `description`, `dosage_form`. Used by the medication scheduling workflow.

### `medication_schedules`
Active medication plan for a patient. References `prescriptions` (optional) and `patient_profiles`. Stores `medication_name`, `dosage`, `frequency`, `start_date`, `end_date`, `is_active`.

### `medication_adherence`
One row per dose event for a schedule: `taken_at`, `was_taken` (boolean), `notes`. Used by the journey agent to track compliance.

### `insurance_companies`
Organisation record for an insurer: `name`, `registration_number` (unique), `contact_email`, `contact_phone`.

### `insurance_staff`
Links an `insurance_staff`-role user to a company. **Tenant column: `company_id`** — drives `require_insurance_context`.

### `patient_insurance`
Insurance policy held by a patient at a company. Carries `policy_number`, `coverage_type`, `valid_from`, `valid_until`, `is_active`. **Tenant column: `company_id`** — policies list is scoped to the caller's company.

### `claims`
Insurance claim raised by a patient against a company for an appointment. Stores `amount_claimed`, `amount_approved`, `status` (enum: `submitted | under_review | approved | rejected | paid`), `submitted_at`, `resolved_at`. **Tenant column: `company_id`** — all insurance routes filter and check by this column.

### `claim_documents`
Supporting documents attached to a claim: `file_path`, `file_type`, `ocr_text`. Access is gated by the parent claim's `company_id`.

### `journey_states`
LangGraph journey state per patient. `current_phase` is one of the `journey_phase` enum values (`symptom_reporting`, `appointment_scheduling`, `prescription_processing`, `medication_monitoring`, `insurance_coordination`, `completed`). `agent_context` (JSONB) holds arbitrary orchestrator state.

### `notifications`
In-app notifications per user: `title`, `message`, `is_read`. Used by the backend to notify patients and staff of status changes.
