# Final verification: review-finding fixes and platform completeness

The fix commit (e56080e) closes all four blockers from the previous review, and each closure is verified by execution rather than by reading alone: the backend suite runs 89 passed / 0 failed / 2 skipped with 85% total coverage; `OCRResultOut` exists in the prescription schema and serves both the upload and stored-OCR endpoints; `uncertain_fields` now carries structured `{key, value, confidence}` objects end to end; the JWT weak-secret guard demonstrably refuses the placeholder secret at startup; and the deprecated `on_event('startup')` was replaced by a lifespan context manager. The React web app builds clean under `tsc && vite build`, and every backend module byte-compiles. However, the final completeness sweep against plan.md surfaced a security gap the previous review did not catch: hospital-wise data isolation is not enforced anywhere in the backend, and the organization fields the web register page collects are silently discarded by the backend register schema, so staff accounts are created with no hospital or company linkage. That combination lets any hospital staff account read every patient in the system and lets an insurance staff account see every company's claims.

**Verdict**: NEEDS_CHANGES

## High-level view

The four previously-blocked findings are genuinely fixed. Coverage went from 77% to 85% through six new extended-test modules that exercise the service paths the prior review called out (appointments 92%, insurance 84%, patients 95%, prescriptions 100%), and the suite is green under the project venv. The OCRResultOut schema is a real prescription-domain Pydantic model with the plan-mandated fields, wired as the response model of both `POST /api/ocr/upload` and `GET /api/prescriptions/{id}/ocr`. The uncertain_fields contract is aligned: the OCR processor now emits `UncertainField` objects, and `ocrApi.ts` consumes the `{key, value, confidence}` shape the backend actually returns. The JWT guard and lifespan migration are small, correct, and verified by execution.

The blocking issue is tenant isolation. The backend connects as the postgres superuser, so the 59 RLS policies in the Supabase migrations never apply to API queries; isolation has to be enforced in the query layer, and it isn't. The hospital router's dashboard, weekly-appointment, and doctors endpoints query globally with no hospital predicate; the patients and appointments list endpoints return all records to any hospital staff or doctor; `appointment_service.list_for_hospital` exists but no router calls it. On the insurance side the dashboards do filter by `company_id` when present, but registration never sets one, so the filter silently degrades to "all claims". Fixing this requires both a query-layer scope (resolve the staff member's hospital/company from the token's user and filter every list/detail query) and an org linkage in registration.

The environment limits remain documented rather than resolved: neither Flutter nor Tesseract is installed on this machine, so the patient APK build and the OCR extraction path cannot be executed here. The Flutter source is self-consistent (all relative imports resolve, every package import is declared in pubspec.yaml) and the SDK install/build commands are documented in docs/setup.md, matching the mitigation the previous review accepted. Tesseract is only acknowledged as optional in the same doc, which is consistent but leaves the OCR happy path untested by execution.

<details>
<summary>Issues (3)</summary>

1. **Hospital-wise data isolation not enforced** — hospital dashboards, doctors list, patient list/detail, and appointment list queries have no hospital predicate; any hospital_staff or doctor token reads cross-hospital data. Enforce per-request scoping by resolving the caller's hospital/company and filtering every query.
2. **Register drops organization linkage** — the web register page sends `organization_name`/`registration_number` but `RegisterRequest` (backend/app/schemas/auth.py) has no org fields, so HospitalStaff and InsuranceStaff rows are created without hospital_id/company_id; plan item 14 requires org_id for staff registration. Add org fields to the schema, create-or-link the organization during register, and reject staff registration without an org.
3. **Insurance staff see all claims when company_id is null** — every insurance dashboard/list query only applies the company filter `if company_id`, and unlinked staff (all staff created via the register endpoint) have null company_id. Make a null company_id fail closed (403) instead of de-scoping the query.
</details>

<details><summary>Details</summary>

### Test coverage and suite health (previously blocked, now verified)

Ran `pytest --cov=app --cov-report=term` from `backend/` under the project venv: 89 passed, 0 failed, 2 skipped, 85% total coverage (1876 statements, 274 missed), up from 77% (426 missed). A plain `pytest` run exits 0 with the same results. The two skips are the Tesseract extraction tests, which self-skip when the binary is absent — not a coverage regression. The new extended-test modules target exactly the low-coverage services named in the prior review: appointment_service 45%→92%, insurance_service 52%→84%, patient_service 62%→95%, prescription_service 66%→100%, notification_service 62%→92%. The previously weak spots are closed; the remaining holes are the OCR router (35%, gated on the missing Tesseract binary) and doctors router (80%), neither below the plan's bar for the overall number. Confidence: confirmed, by execution.

### OCRResultOut schema and endpoint wiring (previously blocked, now verified)

`backend/app/schemas/prescription.py` now defines `OCRResultOut` with the plan-mandated fields (raw_text, structured_data, confidence_score, uncertain_fields) plus mirroring fields from the internal OCR result. It is the `response_model` of `POST /api/ocr/upload` (via a converter that maps the internal `OCRResult` into the prescription-domain model) and of `GET /api/prescriptions/{id}/ocr` (which reconstructs uncertain fields from the stored structured_data). The imports are exercised by the passing prescription test modules, and the whole package byte-compiles. Confidence: confirmed, by code read plus a green suite.

### uncertain_fields contract alignment (previously blocked, now verified)

The backend `UncertainField` model is `{key, value, confidence}`, produced by the OCR processor for every word below the 60-confidence threshold, and `hospital-insurance-web/src/api/ocrApi.ts` now maps that shape into the viewer's edit list. The amber-highlight review workflow the prior review called broken is wired correctly on both sides. Confidence: confirmed.

### JWT secret guard and lifespan migration (non-blocking fixes, verified)

`_validate_config` in `app/main.py` rejects the placeholder secret and any secret under 32 characters, and it runs inside the lifespan context manager that replaced `on_event('startup')`. Verified by execution: booting the app with `JWT_SECRET` set to the placeholder raises `RuntimeError` at startup, and booting with the real 58-character dev secret reaches `/health` cleanly. The DB reachability check in the same lifespan logs a warning instead of crashing, so only a weak secret is fatal at startup. Confidence: confirmed, by execution.

### Tenant isolation absent from the backend (confirmed, blocking)

The RLS policies in the Supabase migrations (59 policies across 19 tables, matching the plan's table list) are real, but they cannot protect the API: the backend connects as `postgres` over the service connection, which bypasses RLS entirely. That makes the query layer the only enforcement point, and it has none. Concrete confirmed gaps: `GET /api/hospital/dashboard/*` and `/api/hospital/doctors` build unscoped selects over all appointments, patients, prescriptions, and doctors; `GET /api/patients` and `GET /api/patients/{id}` hand any hospital_staff or doctor token every patient profile in the database with no assignment check, contradicting plan item 15's "hospital staff can access assigned patients"; `GET /api/appointments` returns all appointments to any staff or doctor. `appointment_service.list_for_hospital` implements the correct filter but no router calls it — it is dead code. The insurance dashboards do the right thing when `company_id` is set (seed data links its insurance staff to a company), but the filter is conditional and a null `company_id` widens the query to every company's claims instead of narrowing it to none. Fix direction: resolve the caller's org from HospitalStaff/InsuranceStaff by user_id in a dependency, require it for staff-role endpoints, and thread it into every list and detail query; make a missing org a 403, not an unfiltered select.

### Organization registration is broken end to end (confirmed, blocking, cause of the isolation gap)

The web register page collects organization name, registration number, and address for both roles, but the backend `RegisterRequest` accepts only email, password, role, and full_name. FastAPI ignores the extra body fields, so `auth_service.register` creates `HospitalStaff(user_id=...)` and `InsuranceStaff(user_id=...)` rows with no hospital_id or company_id. Plan item 14 explicitly requires org_id for hospital and insurance registration. Even the org-selecting UI on the hospital side of the register form never reaches the database. This is the root cause of the insurance-side data leak and makes hospital-side isolation impossible to enforce later — there is no linkage to filter by.

### Voice input, emergency safety, and prediction/status separation (plan cross-cutting requirements, verified)

The symptom report screen defaults to `en_IN` with a Tamil `ta_IN` toggle, and the voice widget resolves the requested locale with an exact-then-prefix match, showing a SnackBar and falling back to text input when the locale is unavailable — the fallback behavior the plan's cross-cutting notes require. The symptom agent's safety post-processing forces `should_see_doctor = true` and prepends "Seek emergency care immediately." for any critical triage, so the emergency path never depends on the LLM's own recommendation, and nothing downstream gates emergency advice on the insurance prediction: the claim eligibility agent produces `ClaimEligibilityOutput` (is_eligible, confidence, reasons) while claim status only changes through the insurance-staff `PUT /claims/{id}/status` endpoint. Confidence: confirmed.

### Mobile and OCR build verification remains environment-limited (accepted mitigation, unchanged)

Neither Flutter nor Tesseract is installed, so `flutter build apk --debug`, `flutter test`, and the OCR extraction tests cannot run here. The Flutter mitigation holds: all relative imports resolve, all package imports are declared in pubspec.yaml, and docs/setup.md documents SDK install plus the full build/test command sequence. Tesseract is acknowledged in the same doc as optional with auto-skipping tests. Both were accepted by the previous review as environment constraints documented in context.json ("Tesseract OCR must be installed separately"; Flutter SDK absent), so they stay non-blocking, but neither the APK build nor the OCR happy path has ever been proven by execution on this machine.

### Minor gaps (non-blocking)

`docker-compose.override.yml` from plan item 1 was never created (the `.gitignore` entry for it exists, the file does not). The root README covers architecture, ports, and setup, and docs/setup.md covers environment setup, but no dedicated architecture.md or database.md exist — the plan only requires README plus setup-style content, so this is a documentation-thinness note, not a plan violation. The single web login/register pair with the Hospital/Insurance role selector, patient-only mobile registration (`role: 'patient'` hard-coded in the auth repository), the green frontend build, and the 19-table RLS-covered schema all check out. The 839 KB main bundle triggers Vite's chunk-size warning; code-splitting the route-level pages would clear it.

<details>
<summary>File map</summary>

- `backend/app/schemas/prescription.py` — OCRResultOut, OCRWordOut, UncertainFieldOut added
- `backend/app/routers/ocr.py` — OCRResultOut response model, internal-result converter, PDF/image dispatch
- `backend/app/routers/prescriptions.py` — GET /{id}/ocr returning stored OCR as OCRResultOut
- `backend/app/ocr/{schemas,processor}.py` — uncertain_fields as structured UncertainField objects
- `backend/app/main.py` — lifespan context manager, JWT secret startup guard
- `backend/tests/*_extended.py` — six new test modules closing the coverage gap
- `hospital-insurance-web/src/api/ocrApi.ts` — uncertain_fields mapping to {key,value,confidence}
- `patient-app/lib/**` — provider/repository adjustments consistent with the aligned schemas
- `docs/setup.md` — Flutter SDK install and build instructions
- `.gitignore` — coverage artifact ignored
</details>

</details>
