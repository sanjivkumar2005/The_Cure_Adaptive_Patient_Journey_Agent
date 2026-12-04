# Implementation Plan — Tenant Isolation, Org Registration, and Remaining Review Findings

Source of truth: `.agents/tasks/verdict.json` (3 blocking, 4 non-blocking) and
`.agents/tasks/final-review.md`. Repo state: branch `master`, backend suite green
(89 passed / 2 skipped, 85% cov), web build green. All commands below run from
`d:\THE_CURE` unless noted. Backend tests run with the project venv
(`backend\venv\Scripts\python`); conftest uses in-memory SQLite, so no live DB is needed.

Key codebase facts driving the plan:

- `app/dependencies.py` has only `get_current_user`; `app/security/rbac.py` has `require_role`.
- Backend connects as `postgres` (bypasses Supabase RLS) — the query layer is the only
  enforcement point. `appointment_service.list_for_hospital` exists but is dead code.
- `Appointment.doctor_id` references `users.id` (not `doctors.id`). `Prescription` has no
  `hospital_id`; hospital scope for prescriptions must go through
  `Prescription.appointment_id → Appointment.hospital_id`.
- `RegisterRequest` (`backend/app/schemas/auth.py`) has no org fields; the web register page
  sends `organization_name/registration_number/address/phone/contact_email/contact_phone/job_title`.
- Web login (`LoginPage.tsx`) consumes `res.user.role` — backend `TokenResponse` returns only
  `role`/`user_id`, so web login is currently broken at runtime; fixing it is part of item 2.
- `auth_service.register` creates no `Doctor` row for role `doctor`; doctor hospital linkage
  must be created at registration for doctor-scoped queries to work.
- Existing tests register hospital/insurance staff with NO org fields in
  `test_security.py`, `test_symptoms.py`, `test_patients.py`, `test_appointments.py`,
  `test_appointments_extended.py`, `test_medications.py`, `test_journey.py`,
  `test_hospital_extended.py`, `test_insurance_extended.py` — these must be updated once
  org-less staff registration is rejected with 400.

Design decisions (chosen, not left open):

- Tenant context comes only from the verified JWT user → staff/doctor table lookup.
  `hospital_id`/`company_id` request params are never trusted for scoping.
- Hospital "care relationship" = the patient has an appointment with
  `Appointment.hospital_id == H` (prescriptions reach the hospital only through their
  appointment, so the appointment check subsumes them).
- Cross-tenant access to an existing record returns **403**; non-existent record returns 404.
- Org linkage at registration is create-or-link: match on `registration_number` first, then
  exact `name`; otherwise create the `Hospital`/`InsuranceCompany` row.
- `role: doctor` registration also accepts the org payload and creates the `Doctor` row
  linked to the hospital (plus `specialisation`/`license_number` optional fields).
- Web keeps its `Hospital`/`Insurance` role routing; `TokenResponse` gains a `user` object
  with `role` + `organization_id`/`organization_name` so routing and dashboards work.
- Docker: a committed base `docker-compose.yml` (postgres 16 on 54322 matching
  `DATABASE_URL`, backend service) plus `docker-compose.override.yml` with local port/env
  wiring; a minimal `backend/Dockerfile` is added for the backend service.

- [ ] 1. Extend auth schemas with org fields and enriched identity.
      Add to `RegisterRequest`: `organization_name`, `registration_number`, `address`,
      `phone`, `contact_email`, `contact_phone`, `job_title`, `specialisation`,
      `license_number` (all `Optional[str]` except the first two). Extend `UserOut` with
      `full_name`, `job_title`, `organization_id`, `organization_name` (all Optional).
      Extend `TokenResponse` with a `user: UserOut` field (keep `role`/`user_id` for the
      Flutter app, which reads only `access_token`/`token_type`).
      Files: backend/app/schemas/auth.py
      Verify: `backend\venv\Scripts\python -m py_compile backend\app\schemas\auth.py` and
      `backend\venv\Scripts\python -m pytest backend\tests\test_auth.py` (still passing).

- [ ] 2. Implement org-linked registration and enriched login/me.
      In `auth_service.register`: for `hospital_staff`, resolve-or-create the `Hospital`
      (match `registration_number`, then name; else create with address/phone) and create
      `HospitalStaff(hospital_id=..., job_title=...)`; for `insurance_staff`, same for
      `InsuranceCompany` + `InsuranceStaff(company_id=...)`; for `doctor`, resolve-or-create
      hospital and create `Doctor(hospital_id=..., specialisation=..., license_number=...)`.
      Any of these three roles without `organization_name`+`registration_number` → 400
      "Organization name and registration number are required for staff registration".
      Patients ignore org fields. In `login`, build the `user` object (id, email, role,
      full_name from PatientProfile, org id/name from the staff/doctor row) and return it
      in `TokenResponse`. Make `/api/auth/me` accept `db` and return the enriched `UserOut`
      (same lookup helper, e.g. `auth_service.build_user_out(db, user)`).
      Files: backend/app/services/auth_service.py, backend/app/routers/auth.py
      Verify: register a hospital staff with org fields via the test client (201, staff row
      has hospital_id); register without org (400); login returns `user.role` and
      `user.organization_id`; `/api/auth/me` shows org identity.

- [ ] 3. Add tenant-context dependencies.
      In `app/dependencies.py` add `require_hospital_context` (resolves `hospital_id` from
      `HospitalStaff.user_id` for hospital_staff, from `Doctor.user_id` for doctor; 403
      "No hospital linkage for this account" when missing) and `require_insurance_context`
      (resolves `company_id` from `InsuranceStaff.user_id`; 403 when missing/None). Both
      return a small dataclass carrying the resolved org id; they must depend on
      `get_current_user` and the session, and never read org ids from request params.
      Files: backend/app/dependencies.py
      Verify: py_compile; unit-check via the isolation tests in item 8.

- [ ] 4. Scope the hospital router and add scoped doctor create/update.
      `dashboard/stats`: all four counts filtered by the resolved `hospital_id`
      (appointments at H; active patients = distinct patients with an appointment at H;
      pending prescriptions = prescriptions whose appointment is at H; available doctors =
      `Doctor.hospital_id == H`). `dashboard/weekly-appointments`: only appointments at H.
      `/api/hospital/doctors`: hospital_staff see only doctors with
      `hospital_id == H`; drop `patient` from this route (patients use `/api/doctors`).
      In `routers/doctors.py`: scope the hospital_staff list to H (patients still get the
      full directory, needed for booking); add `POST /api/doctors` (hospital_staff only —
      creates a `User(role="doctor")` + `Doctor` row at the caller's hospital, validating
      email/password like register) and `PUT /api/doctors/{id}` (update
      specialisation/license_number/is_available only when `doctor.hospital_id == H`, else 403).
      Files: backend/app/routers/hospital.py, backend/app/routers/doctors.py,
      backend/app/models/hospital.py (no change needed), backend/app/schemas/doctor.py (new
      DoctorCreate/DoctorUpdate), backend/app/services/doctor_service.py (new, if you prefer
      logic out of the router — follow the service pattern of patient_service).
      Verify: hospital dashboard/doctors tests with two hospitals return only H's rows.

- [ ] 5. Scope patients: list, detail, full-profile.
      Add `patient_service.patient_ids_with_care(db, hospital_id)` (distinct
      `Appointment.patient_id` where `hospital_id == H`) and
      `patient_service.has_care_relationship(db, patient_user_id, hospital_id)`.
      `GET /api/patients`: require hospital context; return only patients in the care set
      (search still applies within it). `GET /api/patients/{id}`, `/full`, `/full-profile`:
      hospital staff/doctor get 403 unless a care relationship exists; patients keep using
      `/me` only (these routes are already role-gated to staff/doctor). The `/me` and
      `PUT /me` endpoints already derive identity from the token — leave them.
      Files: backend/app/routers/patients.py, backend/app/services/patient_service.py
      Verify: staff of hospital A listing patients sees only patients with appointments at A;
      cross-hospital detail returns 403.

- [ ] 6. Scope appointments.
      `GET /api/appointments` (list_all): hospital_staff → `appointment_service.list_for_hospital`
      with status/patient_id/sort/limit applied; doctor → `list_for_doctor(current_user.id)`
      with the same filters. `GET /api/appointments/{id}`: patient → own appointment;
      hospital_staff → `appointment.hospital_id == H`; doctor → `appointment.doctor_id == current_user.id`
      or appointment at the doctor's hospital; wrong tenant → 403. Same guard on
      `PUT /{id}/status`. Keep `POST` (patient-owns) and `DELETE` (already patient-checked).
      `GET /my` unchanged for patients/doctors; return `[]` for unlinked staff is fine.
      Files: backend/app/routers/appointments.py, backend/app/services/appointment_service.py
      (add a scoped `list_hospital_filtered` helper and `ensure_access` checks)
      Verify: staff A cannot list or fetch hospital B appointments (empty list / 403).

- [ ] 7. Scope prescriptions.
      `GET /api/prescriptions/patient/{patient_id}`: role patient → only own
      `patient_id == current_user.id` (else 403); doctor/hospital_staff → care relationship
      with the caller's hospital. `GET /{id}` and `/{id}/ocr`: patient → own; doctor →
      prescription authored by them or care relationship; hospital_staff → care
      relationship. `PUT /{id}/verify` (doctor): own prescription or care relationship.
      `POST /` (create, staff/doctor): the target patient must have a care relationship
      with the caller's hospital (403 otherwise).
      Files: backend/app/routers/prescriptions.py, backend/app/services/prescription_service.py
      Verify: cross-hospital prescription reads return 403/404; patient A cannot read
      patient B's prescriptions.

- [ ] 8. Fail-closed insurance scoping.
      Replace every `if company_id:` conditional with `require_insurance_context` on:
      `/api/insurance/dashboard/stats`, `/dashboard/claim-distribution`, `/claims`,
      `/claims/{id}`, `/claims/{id}/status`, `/claims/{id}/documents` (GET and POST),
      `/policies`. Claims list filters by the resolved company; claim detail/status/
      documents return 403 when `claim.company_id != ctx.company_id` (patients only see
      their own claims). Policies list (`/policies`) becomes insurance_staff-only and
      company-scoped (`PatientInsurance.company_id == ctx.company_id`) — remove
      hospital_staff from it (the hospital web app never calls it; hospital full-profile
      views keep their own patient-scoped query).
      Files: backend/app/routers/insurance.py, backend/app/services/insurance_service.py
      (add company checks to get/update claim paths)
      Verify: insurance staff without company linkage get 403 on all of the above;
      company X staff cannot see company Y claims (403 on detail, absent from lists).

- [ ] 9. Registration/org test module + fix broken existing tests.
      New `backend/tests/test_auth_org.py`: register hospital staff with org payload →
      201 + login `user.organization_id` set + `/api/auth/me` shows org; insurance staff
      same for company; staff without org → 400; doctor registration creates a `Doctor`
      row linked to the hospital; duplicate `registration_number` links instead of
      creating. Update the staff/doctor registrations in `test_security.py`,
      `test_symptoms.py`, `test_patients.py`, `test_appointments.py`,
      `test_appointments_extended.py`, `test_medications.py`, `test_journey.py`,
      `test_hospital_extended.py`, `test_insurance_extended.py` to send org fields (or use
      the direct-db linking helpers already present in `test_insurance_extended.py`).
      Files: backend/tests/test_auth_org.py (new), the listed test files
      Verify: `backend\venv\Scripts\python -m pytest backend\tests\test_auth_org.py -q` green.

- [ ] 10. Tenant-isolation test module (the task's required execution proof).
      New `backend/tests/test_tenant_isolation.py`: create hospitals A and B with linked
      staff tokens; patients P001 (appointment at A) and P002 (appointment at B). Assert:
      staff A's patient list contains P001 only; staff A fetching P002's
      profile/appointments/prescriptions gets 403/404; staff A's appointments list has
      only A's appointment; dashboard counts only reflect A. Insurance: company X and Y
      with claims; X staff list shows only X claims, Y claim detail → 403; unlinked
      insurance staff (company_id null, created directly via db) → 403 on
      `/api/insurance/claims` and dashboard; unlinked hospital staff → 403 on
      `/api/patients`. Also: patient P001 cannot fetch P002's appointment or prescriptions.
      Files: backend/tests/test_tenant_isolation.py (new)
      Verify: `backend\venv\Scripts\python -m pytest backend\tests\test_tenant_isolation.py -q`
      all pass.

- [ ] 11. Docker local wiring.
      New `backend/Dockerfile` (python:3.11-slim, install requirements.txt, uvicorn on
      8000). New root `docker-compose.yml` with `db` (postgres:16, POSTGRES_PASSWORD
      postgres, port 54322 — matching `DATABASE_URL` in `.env.example`) and `backend`
      (build ./backend, env_file backend/.env, port 8000). New
      `docker-compose.override.yml` with the local port mappings (8000, 54322), a named
      volume for pgdata, and `depends_on` wiring. Document one command in README:
      `docker compose up -d db backend`.
      Files: backend/Dockerfile (new), docker-compose.yml (new),
      docker-compose.override.yml (new), README.md (one short section)
      Verify: `docker compose config` parses (Docker Desktop may be absent; in that case
      at least YAML-parse both files with `python -c "import yaml,sys; ..."`).

- [ ] 12. Code-split the web app.
      Convert `App.tsx` to `React.lazy` for `RegisterPage`, `HospitalLayout`, and
      `InsuranceLayout` inside a `<Suspense fallback>` (the two layouts pull in all their
      pages, so this alone splits the 839 KB bundle). Add `organization_id`/`organization_name`
      optional fields to the `User` type in `src/types/index.ts`.
      Files: hospital-insurance-web/src/App.tsx, hospital-insurance-web/src/types/index.ts
      Verify: `cd hospital-insurance-web; npm run build` — zero errors, no chunk-size
      warning, dist contains multiple chunks.

- [ ] 13. Write architecture and database docs.
      `docs/architecture.md`: system overview (FastAPI backend, LangGraph agents, React
      portal, Flutter app, Supabase Postgres), request flow, auth/RBAC + the new tenant
      scoping dependencies, port map. `docs/database.md`: ER relationships and the
      table-by-table summary derived from `backend/app/models/*` and
      `supabase-local/supabase/migrations/20240001000000_initial_schema.sql` (19 tables:
      users, patient_profiles, hospitals, hospital_staff, doctors, appointments,
      symptoms, symptom_analyses, prescriptions, medication_schedules,
      medication_adherence, insurance_companies, insurance_staff, patient_insurance,
      claims, claim_documents, journey_states, notifications — the migrations also create
      `medications`; state the actual count you find, do not claim 24 if it is not).
      Keep both concise and accurate.
      Files: docs/architecture.md (new), docs/database.md (new)
      Verify: tables listed in database.md match
      `Select-String -Path supabase-local\supabase\migrations\*.sql -Pattern "CREATE TABLE"`
      and the ORM models; doc renders as valid markdown.

- [ ] 14. Full verification and commit.
      From `backend`: `backend\venv\Scripts\python -m pytest --cov=app --cov-report=term` —
      0 failures, coverage ≥ 80%. `python -m py_compile` on every changed backend file.
      From `hospital-insurance-web`: `npm run build` zero errors. Flutter: no SDK on this
      machine — re-verify imports still resolve by reading the changed endpoints' clients
      (no patient_app code should change; if any does, keep it minimal). Commit all work on
      `master` with a message like "fix: enforce tenant isolation, org-linked registration,
      local compose wiring, code-split web, architecture docs".
      Files: all above
      Verify: green suite + build + `git log -1` shows the commit.

Cross-cutting: keep every step buildable; run the affected test files after each backend
item. The convergence loop (fixer + reviewer) runs the full suite and `npm run build`
before the reviewer writes `d:\THE_CURE\.agents\tasks\verdict.json`.
