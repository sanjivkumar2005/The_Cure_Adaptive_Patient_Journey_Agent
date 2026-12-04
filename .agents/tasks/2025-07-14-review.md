# Tenant isolation, org-linked registration, Docker wiring, and web code-splitting

Three commits on master (94c0dd6, b012ffe, bb477de) address every blocking finding from the prior review and close the three non-blocking items. The core work is enforcing hospital/company data isolation in the FastAPI query layer — the only place it can be enforced given the postgres superuser connection — and fixing org-less staff registration so isolation has something to scope against. A pair of tenant-context dependencies resolve the caller's hospital or company from their staff/doctor row, fail closed with 403 when the linkage is absent, and are threaded unconditionally into every hospital- and insurance-scoped route. Supporting work adds Docker wiring, splits the 839 KB React bundle, and writes architecture and database documentation.

Watch for: the `useCurrentPageTitle` Vite chunk lands at 372 KB. It is the lucide-react icon library, not application code, and falls below Vite's warning threshold (confirmed by the clean build output), but it is the natural next target if bundle size matters.

**Verdict**: APPROVED

## High-level view

FEAT-001 adds `organization_name` and `registration_number` to `RegisterRequest` and 400-rejects staff/doctor registration that omits them. `auth_service.register` resolves-or-creates the org row (match on registration number, then exact name, else create) before inserting the `HospitalStaff`, `InsuranceStaff`, or `Doctor` row with the linked org id. Login and `/api/auth/me` now return a `UserOut` with `role`, `organization_id`, and `organization_name`, fixing the broken web login routing.

FEAT-002 adds `require_hospital_context` and `require_insurance_context` to `app/dependencies.py`. Both read the org id exclusively from the staff/doctor table row keyed by the JWT `sub`; request parameters play no role in scoping. Every hospital-scoped list and detail endpoint (`/api/patients`, `/api/appointments`, `/api/hospital/dashboard/*`, `/api/prescriptions`) now depends on these context resolvers. The insurance router drops all `if company_id:` conditional guards — `require_insurance_context` is a hard dependency on the route, so an unlinked staff account never reaches the query layer. `test_tenant_isolation.py` exercises the full isolation matrix (two hospitals, two companies, unlinked staff, patient self-scope) and all 18 tests pass.

FEAT-003 delivers Docker base and override compose files (YAML-validated), splits the React bundle via `React.lazy` for `RegisterPage`, `HospitalLayout`, and `InsuranceLayout`, and adds `docs/architecture.md` and `docs/database.md`. The database doc lists exactly 19 tables, matching the migration `CREATE TABLE` count, with correct names (`symptom_analysis`, `medications` present).

<details>
<summary>Issues (0)</summary>

No blocking or notable concerns remain. All findings from the prior review are resolved.

</details>

<details>
<summary>Details</summary>

### Suite exit code

pytest exits 1 from PowerShell because the asyncio deprecation warning prints to stderr, which PowerShell treats as an error stream. The session line is `120 passed, 2 skipped, 0 failed` — confirmed by reading the output directly. The 2 skips are Tesseract-gated OCR tests, expected and unchanged.

### Web bundle chunk breakdown

The 839 KB monolithic bundle is split into six chunks: `RegisterPage` (7 KB), `InsuranceLayout` (50 KB), `HospitalLayout` (82 KB), and two vendor chunks — the lucide-react icon library (372 KB) and the React/recharts core (318 KB). The icon chunk is large because lucide-react ships one file per icon and tree-shaking isn't complete across the two layout chunks; splitting those layouts further or switching to on-demand icon imports would shrink it.

### Flutter patient-app endpoints (unchanged)

The patient-app calls `/api/appointments/my`, `/api/prescriptions/patient/{own_id}`, `/api/insurance/claims/my`, and `/api/patients/me`. All four use token-identity self-scoping (patient role, `current_user.id` for the predicate) and are outside the hospital/company scoping paths, so no Flutter code changes were required or made.

</details>

<details>
<summary>File map</summary>

- `backend/app/schemas/auth.py` — org fields added to RegisterRequest; UserOut extended; TokenResponse gains `user: UserOut`
- `backend/app/services/auth_service.py` — org-linked registration, resolve-or-create helpers, build_user_out, enriched login
- `backend/app/routers/auth.py` — `/api/auth/me` gains db dependency and calls build_user_out
- `backend/app/dependencies.py` — HospitalContext/InsuranceContext dataclasses; require_hospital_context / require_insurance_context dependencies
- `backend/app/routers/hospital.py` — all dashboard/doctors queries scoped to ctx.hospital_id
- `backend/app/routers/patients.py` — list requires hospital context; detail/full require care relationship
- `backend/app/routers/appointments.py` — list routed through list_for_hospital / list_for_doctor_filtered; detail/status check hospital membership
- `backend/app/routers/prescriptions.py` — _require_prescription_access helper; create checks care relationship
- `backend/app/routers/insurance.py` — require_insurance_context on all staff endpoints; all conditional company_id guards removed
- `backend/app/routers/doctors.py` — POST/PUT scoped to caller's hospital; list scoped for hospital_staff, open for patients
- `backend/app/services/patient_service.py` — patient_ids_with_care, has_care_relationship, hospital_id parameter on list_patients
- `backend/app/services/appointment_service.py` — list_for_hospital gained filters; list_for_doctor_filtered added
- `backend/app/services/doctor_service.py` — new: create_doctor, update_doctor
- `backend/app/services/insurance_service.py` — company_id enforcement in claim detail/status paths
- `backend/app/schemas/doctor.py` — new: DoctorCreate, DoctorUpdate
- `backend/tests/test_tenant_isolation.py` — new: 18 isolation tests covering both hospital and insurance axes
- `backend/tests/test_auth_org.py` — new: org registration, linking, rejection, and identity tests
- `backend/tests/test_*` (9 existing files) — updated to include org fields in staff/doctor registration
- `hospital-insurance-web/src/App.tsx` — React.lazy for RegisterPage, HospitalLayout, InsuranceLayout
- `hospital-insurance-web/src/types/index.ts` — User type gains optional organization_id/organization_name
- `backend/Dockerfile` — new: python:3.11-slim, uvicorn on 8000
- `docker-compose.yml` — new: db + backend services
- `docker-compose.override.yml` — new: local port mappings and pgdata volume
- `docs/architecture.md` — new: system overview, request flow, tenant scoping, port map
- `docs/database.md` — new: 19-table ER summary with tenant-isolation column semantics

Full diff: `git diff da28a5e HEAD` from `d:\THE_CURE`
</details>
