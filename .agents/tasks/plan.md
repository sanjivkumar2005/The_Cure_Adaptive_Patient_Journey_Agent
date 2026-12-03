# THE CURE – Autonomous Patient Journey Agent (APJA)
# Master Implementation Plan

Workspace root: `d:\THE_CURE`
All paths below are relative to that root unless otherwise noted.

---

## Phase 1 – Architecture Docs + Project Scaffolding

- [ ] 1. Create root-level project documentation and configuration files.
       Files:
       - `README.md` – project overview, local setup instructions for all three apps
       - `.env.example` – template for all environment variables (Supabase keys, Groq API key, JWT secret, Tesseract path)
       - `.gitignore` – covers Python venv, node_modules, Flutter build, .env, Supabase local data
       - `docker-compose.override.yml` – empty override placeholder for Supabase
       Verify: files exist and `.env.example` lists every variable referenced across the codebase.

- [ ] 2. Scaffold the backend Python package structure.
       Create the directory tree and empty `__init__.py` markers:
       ```
       backend/
         app/
           __init__.py
           main.py               # FastAPI app entry point
           config.py             # settings via pydantic-settings, reads .env
           database.py           # SQLAlchemy async engine + session factory
           dependencies.py       # shared FastAPI dependencies (get_db, get_current_user)
           models/               # SQLAlchemy ORM models
             __init__.py
           schemas/              # Pydantic request/response schemas
             __init__.py
           routers/              # FastAPI routers, one per domain
             __init__.py
           services/             # Business logic layer
             __init__.py
           agents/               # LangGraph agents
             __init__.py
           ocr/                  # OCR processing service
             __init__.py
           security/             # JWT, hashing, RBAC
             __init__.py
           utils/                # Shared helpers
             __init__.py
         requirements.txt
         .env                    # actual env file (gitignored)
         alembic.ini             # Alembic config (used alongside Supabase migrations)
         alembic/
           env.py
           versions/             # migration scripts
       ```
       Verify: `python -c "import app"` succeeds inside the venv with an empty main.py.

- [ ] 3. Scaffold the shared Hospital + Insurance React website.
       ```
       hospital-insurance-web/
         package.json
         vite.config.ts
         tsconfig.json
         tailwind.config.ts
         postcss.config.js
         index.html
         src/
           main.tsx
           App.tsx
           api/            # Axios instances and API call functions
           components/     # Shared UI components
           pages/          # Route-level page components
           hooks/          # Custom React hooks
           store/          # State management (Zustand or React Context)
           types/          # TypeScript interfaces
           utils/          # Helpers
         public/
       ```
       Verify: `npm run dev` starts the Vite dev server without errors.

- [ ] 4. Scaffold the Flutter patient mobile application.
       Run `flutter create --org com.thecure --project-name the_cure patient-app` then reorganise:
       ```
       patient-app/
         pubspec.yaml            # all dependencies listed
         lib/
           main.dart
           app/
             app.dart            # MaterialApp root with routing
             theme.dart          # Material 3 color scheme (medical blue/teal/white)
           core/
             api/                # Dio client + interceptors
             auth/               # Auth state notifier
             constants/          # API base URL, route names
             utils/
           features/
             auth/
             symptoms/
             appointments/
             prescriptions/
             medications/
             insurance/
             journey/
           shared/
             widgets/            # Reusable widgets
       ```
       Verify: `flutter pub get` succeeds; `flutter build apk --debug` completes without errors.

- [ ] 5. Initialise Supabase local project.
       Run `npx supabase init` inside `d:\THE_CURE\supabase-local\` to create:
       ```
       supabase-local/
         supabase/
           config.toml           # Supabase CLI project config
           migrations/           # SQL migration files (populated in Phase 2)
           seed.sql              # seed data (populated in Phase 2)
           .gitignore
       ```
       Verify: `npx supabase status` shows the project is configured (not yet started).

---

## Phase 2 – Supabase Local Database

- [ ] 6. Write the core database schema migrations.
       Files: `supabase-local/supabase/migrations/20240001000000_initial_schema.sql`
       Tables and their key columns:

       **users** – id (uuid PK), email, role (enum: patient | hospital_staff | insurance_staff | doctor | admin), created_at, updated_at
       **patient_profiles** – id, user_id FK, full_name, date_of_birth, gender, phone, address, blood_type, allergies (text[]), created_at
       **hospitals** – id, name, registration_number, address, phone, email, created_at
       **hospital_staff** – id, user_id FK, hospital_id FK, department, job_title, created_at
       **doctors** – id, user_id FK, hospital_id FK, specialisation, license_number, is_available, created_at
       **appointments** – id, patient_id FK, doctor_id FK, hospital_id FK, scheduled_at, status (enum: pending|confirmed|cancelled|completed), reason, notes, created_at
       **symptoms** – id, patient_id FK, description, severity (1–10), reported_at, voice_input_used (bool), language_used
       **symptom_analysis** – id, symptom_id FK, agent_assessment, recommended_actions (jsonb), urgency_level, created_at
       **prescriptions** – id, appointment_id FK, doctor_id FK, patient_id FK, raw_ocr_text, structured_data (jsonb), confidence_score, is_verified, verified_at, created_at
       **medications** – id, name, description, dosage_form
       **medication_schedules** – id, prescription_id FK, patient_id FK, medication_name, dosage, frequency, start_date, end_date, is_active
       **medication_adherence** – id, schedule_id FK, taken_at, was_taken (bool), notes
       **insurance_companies** – id, name, registration_number, contact_email, contact_phone, created_at
       **insurance_staff** – id, user_id FK, company_id FK, job_title, created_at
       **patient_insurance** – id, patient_id FK, company_id FK, policy_number, coverage_type, valid_from, valid_until, is_active
       **claims** – id, patient_id FK, appointment_id FK, company_id FK, amount_claimed, amount_approved, status (enum: submitted|under_review|approved|rejected|paid), submitted_at, resolved_at
       **claim_documents** – id, claim_id FK, file_path, file_type, ocr_text, uploaded_at
       **journey_states** – id, patient_id FK, current_phase (enum), agent_context (jsonb), last_updated
       **notifications** – id, user_id FK, title, message, is_read, created_at

       Verify: `npx supabase db reset` applies migration with zero errors.

- [ ] 7. Write Row Level Security policies.
       File: `supabase-local/supabase/migrations/20240001000001_rls_policies.sql`
       Policies:
       - Patients can only read/write their own profile, symptoms, appointments, prescriptions, medication schedules, adherence records, and journey states.
       - Hospital staff can read patients assigned to their hospital; doctors can write appointments and prescriptions for their own patients.
       - Insurance staff can read claims and claim documents belonging to their company.
       - Admin role bypasses all RLS.
       Enable RLS on every table listed in item 6.
       Verify: `npx supabase db reset` succeeds; psql query as a non-admin user returns 0 rows from another user's patient_profile.

- [ ] 8. Write seed data.
       File: `supabase-local/supabase/seed.sql`
       Insert:
       - 1 admin user, 1 hospital, 2 doctors, 2 hospital staff users
       - 1 insurance company, 1 insurance staff user
       - 2 patient users with profiles
       - Sample appointments, prescriptions (with dummy OCR text), medication schedules
       - Sample claims
       All passwords hashed with bcrypt (pre-computed hash for a known test password).
       Verify: `npx supabase db reset` applies seed without FK or constraint errors; row counts match expected values.

---

## Phase 3 – FastAPI Backend

- [ ] 9. Implement backend configuration and database connection.
       Files:
       - `backend/app/config.py` – `Settings` class using `pydantic-settings`: DATABASE_URL, JWT_SECRET, JWT_ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES, GROQ_API_KEY, TESSERACT_CMD, SUPABASE_URL, SUPABASE_ANON_KEY, UPLOAD_DIR, MAX_FILE_SIZE_MB
       - `backend/app/database.py` – async SQLAlchemy engine using `asyncpg`, `AsyncSession` factory, `get_db` dependency
       - `backend/requirements.txt` – fastapi, uvicorn[standard], sqlalchemy[asyncio], asyncpg, pydantic-settings, python-jose[cryptography], passlib[bcrypt], python-multipart, pillow, pytesseract, pdf2image, langchain, langchain-groq, langgraph, groq, aiofiles, python-dotenv
       Verify: `uvicorn app.main:app --reload` starts on port 8000 with no import errors.

- [ ] 10. Implement security layer: password hashing, JWT, RBAC.
        Files:
        - `backend/app/security/hashing.py` – `hash_password(plain)` → bcrypt hash; `verify_password(plain, hashed)` → bool
        - `backend/app/security/jwt.py` – `create_access_token(data, expires_delta)` and `decode_token(token)` using python-jose; token payload includes `sub` (user_id), `role`, `exp`
        - `backend/app/security/rbac.py` – `require_role(*roles)` FastAPI dependency factory that reads the current JWT and asserts the role is in the allowed set; raises HTTP 403 otherwise
        - `backend/app/dependencies.py` – `get_current_user(token: str = Depends(oauth2_scheme), db = Depends(get_db))` resolves JWT → user record
        Verify: unit test `pytest backend/tests/test_security.py` passes (create this test alongside the implementation).

- [ ] 11. Implement SQLAlchemy ORM models.
        File: `backend/app/models/` – one file per domain group:
        - `users.py` – User, PatientProfile
        - `hospital.py` – Hospital, HospitalStaff, Doctor
        - `appointment.py` – Appointment
        - `symptom.py` – Symptom, SymptomAnalysis
        - `prescription.py` – Prescription
        - `medication.py` – Medication, MedicationSchedule, MedicationAdherence
        - `insurance.py` – InsuranceCompany, InsuranceStaff, PatientInsurance, Claim, ClaimDocument
        - `journey.py` – JourneyState
        - `notification.py` – Notification
        Each model maps exactly to the schema in item 6. Use `Mapped` / `mapped_column` (SQLAlchemy 2.x style).
        Verify: `python -c "from app.models import *"` imports cleanly; Alembic autogenerate produces no diff against the existing Supabase schema.

- [ ] 12. Implement Pydantic schemas.
        File: `backend/app/schemas/` – one file per domain, mirroring models:
        - `auth.py` – LoginRequest, RegisterRequest, TokenResponse, UserOut
        - `patient.py` – PatientProfileCreate, PatientProfileOut, PatientProfileUpdate
        - `hospital.py` – HospitalOut, DoctorOut, HospitalStaffOut
        - `appointment.py` – AppointmentCreate, AppointmentOut, AppointmentUpdate
        - `symptom.py` – SymptomCreate, SymptomOut, SymptomAnalysisOut
        - `prescription.py` – PrescriptionCreate, PrescriptionOut, OCRResultOut (includes raw_text, structured_data, confidence_score, uncertain_fields)
        - `medication.py` – MedicationScheduleOut, AdherenceCreate, AdherenceOut
        - `insurance.py` – InsuranceCompanyOut, PolicyOut, ClaimCreate, ClaimOut, ClaimDocumentOut
        - `journey.py` – JourneyStateOut, JourneyPhaseUpdate
        - `notification.py` – NotificationOut
        Verify: `python -c "from app.schemas import *"` imports cleanly.

- [ ] 13. Implement the OCR service.
        Files:
        - `backend/app/ocr/processor.py` – `OCRProcessor` class with:
          - `preprocess_image(image: PIL.Image) → PIL.Image`: grayscale conversion, resizing to minimum 300 DPI equivalent, Gaussian noise removal (PIL filter), Otsu thresholding
          - `extract_from_image(file_bytes: bytes, mime_type: str) → OCRResult`: runs pytesseract with `output_type=Output.DICT`; computes per-word confidence; flags words with confidence < 60 as uncertain
          - `extract_from_pdf(file_bytes: bytes) → list[OCRResult]`: uses pdf2image to convert each page to PIL Image, then calls `extract_from_image` per page
          - `validate_file(filename: str, file_bytes: bytes, max_mb: int) → None`: checks extension (png, jpg, jpeg, pdf) and size; raises `HTTPException(422)` on failure
        - `backend/app/ocr/schemas.py` – `OCRResult(BaseModel)`: raw_text, words (list of word+confidence), uncertain_fields (list[str]), page_number, overall_confidence
        - `backend/app/routers/ocr.py` – POST `/api/ocr/upload` accepts multipart file upload, calls OCRProcessor, returns OCRResult JSON; stores file to UPLOAD_DIR with a UUID filename
        Verify: `pytest backend/tests/test_ocr.py` passes with a sample PNG fixture (a simple text image).

- [ ] 14. Implement authentication router and service.
        Files:
        - `backend/app/services/auth_service.py` – `register(db, req: RegisterRequest) → User`: validates unique email, hashes password, inserts User row, inserts role-specific profile row (PatientProfile, HospitalStaff, or InsuranceStaff) in one transaction; `login(db, req: LoginRequest) → TokenResponse`: verifies credentials, issues JWT
        - `backend/app/routers/auth.py` – POST `/api/auth/register`, POST `/api/auth/login`, GET `/api/auth/me`
        Register accepts `role` field (patient | hospital_staff | insurance_staff). Hospital/insurance registrations also require org_id (hospital or company id). Patient registrations require basic profile fields.
        Verify: `pytest backend/tests/test_auth.py` covers register, duplicate email, login with wrong password, and /me with valid token.

- [ ] 15. Implement patient router and service.
        Files:
        - `backend/app/services/patient_service.py` – CRUD for PatientProfile; `get_patient_full_profile(db, patient_id)` returns profile + active insurance + current journey state
        - `backend/app/routers/patients.py` – GET/PUT `/api/patients/me`, GET `/api/patients/{id}` (doctor/staff only), GET `/api/patients/{id}/full-profile`
        RBAC: patients can only access their own profile; doctors and hospital staff can access assigned patients.
        Verify: `pytest backend/tests/test_patients.py` passes.

- [ ] 16. Implement symptoms router and service.
        Files:
        - `backend/app/services/symptom_service.py` – create symptom record; retrieve symptom history for a patient
        - `backend/app/routers/symptoms.py` – POST `/api/symptoms`, GET `/api/symptoms/my-history`
        After symptom creation, enqueue a background task (`fastapi BackgroundTasks`) that calls the Symptom Analysis Agent (Phase 4); store result in `symptom_analysis` table.
        Verify: `pytest backend/tests/test_symptoms.py` creates a symptom and confirms the record exists.

- [ ] 17. Implement appointments router and service.
        Files:
        - `backend/app/services/appointment_service.py` – create, list, update status, cancel
        - `backend/app/routers/appointments.py` – POST `/api/appointments`, GET `/api/appointments/my`, PUT `/api/appointments/{id}/status`, DELETE `/api/appointments/{id}`
        Doctors see their own appointment list; patients see theirs; hospital staff see all for their hospital.
        Verify: `pytest backend/tests/test_appointments.py` passes.

- [ ] 18. Implement prescriptions router and service.
        Files:
        - `backend/app/services/prescription_service.py` – create prescription with OCR data; mark as verified; extract structured medication info from OCR text using the AI Prescription Agent (Phase 4)
        - `backend/app/routers/prescriptions.py` – POST `/api/prescriptions`, GET `/api/prescriptions/{id}`, PUT `/api/prescriptions/{id}/verify`, GET `/api/prescriptions/patient/{patient_id}`
        Verify: `pytest backend/tests/test_prescriptions.py` passes.

- [ ] 19. Implement medication router and service.
        Files:
        - `backend/app/services/medication_service.py` – create schedule from verified prescription; list schedules; record adherence
        - `backend/app/routers/medications.py` – POST `/api/medications/schedules`, GET `/api/medications/schedules/my`, POST `/api/medications/adherence`, GET `/api/medications/adherence/{schedule_id}`
        Verify: `pytest backend/tests/test_medications.py` passes.

- [ ] 20. Implement insurance router and service.
        Files:
        - `backend/app/services/insurance_service.py` – manage patient policies; submit and process claims; update claim status
        - `backend/app/routers/insurance.py` – GET `/api/insurance/policies/my`, POST `/api/insurance/claims`, GET `/api/insurance/claims/my`, GET `/api/insurance/claims/{id}`, PUT `/api/insurance/claims/{id}/status` (insurance staff only), POST `/api/insurance/claims/{id}/documents`
        Verify: `pytest backend/tests/test_insurance.py` passes.

- [ ] 21. Implement notifications router and service.
        Files:
        - `backend/app/services/notification_service.py` – create notification for user; list unread; mark read
        - `backend/app/routers/notifications.py` – GET `/api/notifications`, PUT `/api/notifications/{id}/read`, PUT `/api/notifications/read-all`
        Verify: `pytest backend/tests/test_notifications.py` passes.

- [ ] 22. Implement journey state router.
        Files:
        - `backend/app/services/journey_service.py` – get or create journey state; advance phase; store agent context
        - `backend/app/routers/journey.py` – GET `/api/journey/my`, PUT `/api/journey/phase`
        Verify: `pytest backend/tests/test_journey.py` passes.

- [ ] 23. Wire up FastAPI app and configure CORS.
        File: `backend/app/main.py`
        - Create `FastAPI(title="THE CURE API", version="1.0.0")` instance
        - Add `CORSMiddleware` allowing origins: `http://localhost:5173` (web) and `http://10.0.2.2:8000` (Android emulator)
        - Include all routers with prefix `/api`
        - Add `/health` endpoint returning `{"status": "ok"}`
        - Add startup event: verify DB connection
        Verify: `uvicorn app.main:app --reload` and `curl http://localhost:8000/health` returns `{"status":"ok"}`.

---

## Phase 4 – AI Agents + LangGraph Journey Orchestrator

- [ ] 24. Implement shared agent utilities and state definitions.
        Files:
        - `backend/app/agents/state.py` – `PatientJourneyState(TypedDict)`: patient_id, current_phase, symptoms, symptom_analysis, appointments, prescriptions, medications, claims, messages (list[BaseMessage]), next_action, error
        - `backend/app/agents/tools.py` – LangChain `@tool` functions wrapping DB queries: `get_patient_profile`, `get_symptom_history`, `get_appointments`, `get_prescriptions`, `get_medication_schedules`, `get_active_claims`; each takes patient_id and returns JSON string
        - `backend/app/agents/llm.py` – `get_llm()` factory returning `ChatGroq(model="llama-3.3-70b-versatile", temperature=0, api_key=settings.GROQ_API_KEY)` with structured output support
        Verify: `python -c "from app.agents.llm import get_llm; get_llm()"` succeeds (requires GROQ_API_KEY in .env).

- [ ] 25. Implement the Symptom Analysis Agent.
        File: `backend/app/agents/symptom_agent.py`
        - `SymptomAnalysisOutput(BaseModel)`: urgency_level (low|medium|high|critical), assessment (str), recommended_actions (list[str]), should_see_doctor (bool), specialisation_needed (str | None)
        - Build a simple LangGraph graph: single `analyze` node that calls `llm.with_structured_output(SymptomAnalysisOutput)` with a system prompt focused on triage
        - Safety validation: if urgency_level is `critical`, always set `should_see_doctor = True` and prepend "Seek emergency care immediately." to recommended_actions
        - `run_symptom_analysis(symptom_text: str, patient_history: dict) → SymptomAnalysisOutput`
        Verify: `pytest backend/tests/test_agents.py::test_symptom_agent` passes with a mocked LLM response.

- [ ] 26. Implement the Prescription Analysis Agent.
        File: `backend/app/agents/prescription_agent.py`
        - `MedicationItem(BaseModel)`: name, dosage, frequency, duration, instructions
        - `PrescriptionAnalysisOutput(BaseModel)`: medications (list[MedicationItem]), doctor_name, date, diagnosis, notes, extraction_confidence (float)
        - Graph: `extract` node calls LLM with OCR raw text; `validate` node checks for required fields (name, dosage, frequency); if any field is missing, sets confidence < 0.7 and flags the field
        - `run_prescription_analysis(ocr_text: str) → PrescriptionAnalysisOutput`
        Verify: `pytest backend/tests/test_agents.py::test_prescription_agent` passes.

- [ ] 27. Implement the Medication Reminder Agent.
        File: `backend/app/agents/medication_agent.py`
        - `MedicationReminderOutput(BaseModel)`: schedule_id, patient_id, medication_name, next_dose_time (datetime), message (str)
        - Logic: given a list of medication schedules, compute the next upcoming dose time for each; generate a human-readable reminder message
        - `run_medication_reminders(schedules: list[dict], patient_name: str) → list[MedicationReminderOutput]`
        - This agent does NOT call the LLM for schedule computation (pure rule-based); it only calls the LLM to generate the natural-language reminder message
        Verify: `pytest backend/tests/test_agents.py::test_medication_agent` passes.

- [ ] 28. Implement the Insurance Claim Agent.
        File: `backend/app/agents/insurance_agent.py`
        - `ClaimEligibilityOutput(BaseModel)`: is_eligible (bool), confidence (float), reasons (list[str]), recommended_amount (float | None), flags (list[str])
        - Graph: `check_policy` node verifies patient has active coverage; `assess_claim` node calls LLM to evaluate claim against policy type and appointment/prescription data; `validate` node applies rule-based eligibility rules (e.g., policy must be active, claim date within policy period)
        - `run_claim_assessment(claim_data: dict, policy_data: dict, medical_data: dict) → ClaimEligibilityOutput`
        Verify: `pytest backend/tests/test_agents.py::test_insurance_agent` passes.

- [ ] 29. Implement the Journey Orchestrator (central LangGraph coordinator).
        File: `backend/app/agents/journey_orchestrator.py`
        - `JourneyOrchestrator` class wrapping a LangGraph `StateGraph[PatientJourneyState]`
        - Nodes:
          - `route` – reads `current_phase` and routes to the appropriate agent node
          - `symptom_analysis` – calls SymptomAnalysisAgent, updates state
          - `appointment_coordination` – checks doctor availability, suggests appointments
          - `prescription_processing` – calls PrescriptionAnalysisAgent on pending prescriptions
          - `medication_monitoring` – calls MedicationReminderAgent, creates notifications
          - `insurance_coordination` – calls InsuranceClaimAgent on pending claims
          - `journey_complete` – marks journey as completed, creates summary notification
        - Edges: `route` has conditional edges to each agent node; each agent node edges back to `route`; `journey_complete` is a terminal node
        - `run(patient_id: str, db: AsyncSession) → PatientJourneyState`
        - `POST /api/journey/run` endpoint (in `backend/app/routers/journey.py`) triggers orchestrator as a background task
        Verify: `pytest backend/tests/test_agents.py::test_journey_orchestrator` passes with mocked sub-agents.

---

## Phase 5 – Hospital + Insurance Shared React Website

- [ ] 30. Implement shared design system and layout components.
        Files:
        - `hospital-insurance-web/src/components/layout/Sidebar.tsx` – collapsible left sidebar with role-aware navigation items; medical blue (#0EA5E9) active state; icons from lucide-react
        - `hospital-insurance-web/src/components/layout/TopBar.tsx` – page title, user avatar, logout button, notification bell
        - `hospital-insurance-web/src/components/layout/PageLayout.tsx` – wraps Sidebar + TopBar + main content area; `<PageLayout title="..." description="...">` pattern
        - `hospital-insurance-web/src/components/ui/StatsCard.tsx` – single metric card: label, value, optional trend indicator
        - `hospital-insurance-web/src/components/ui/StatusBadge.tsx` – coloured pill for Pending/Confirmed/Approved/Rejected/Completed
        - `hospital-insurance-web/src/components/ui/DataTable.tsx` – generic table with column config, pagination, search input, empty-state slot
        - `hospital-insurance-web/src/components/ui/LoadingSpinner.tsx`
        - `hospital-insurance-web/src/components/ui/Modal.tsx` – accessible dialog wrapper
        - `hospital-insurance-web/tailwind.config.ts` – extend colors: `medical-blue: '#0EA5E9'`, `medical-teal: '#14B8A6'`, custom font (Inter via CDN)
        Verify: `npm run build` succeeds with no TypeScript errors.

- [ ] 31. Implement shared authentication pages and state.
        Files:
        - `hospital-insurance-web/src/pages/auth/LoginPage.tsx` – email + password form; on submit POST `/api/auth/login`; on success store JWT in `localStorage` and redirect to dashboard based on role
        - `hospital-insurance-web/src/pages/auth/RegisterPage.tsx` – role selector (Hospital | Insurance Company), org details fields (conditionally shown), user details; POST `/api/auth/register`
        - `hospital-insurance-web/src/store/authStore.ts` – Zustand store: `user`, `token`, `login(token, user)`, `logout()`, `isAuthenticated`
        - `hospital-insurance-web/src/hooks/useAuth.ts` – thin hook over `authStore`
        - `hospital-insurance-web/src/api/axiosClient.ts` – Axios instance with `baseURL = import.meta.env.VITE_API_URL`; request interceptor injects `Authorization: Bearer <token>`; response interceptor catches 401 and redirects to `/login`
        - `hospital-insurance-web/src/App.tsx` – React Router routes: `/login`, `/register`, `/hospital/*`, `/insurance/*`; protected route wrapper that checks `isAuthenticated`
        Verify: `npm run build` succeeds; login form renders at `/login`; unauthenticated access to `/hospital/dashboard` redirects to `/login`.

- [ ] 32. Implement Hospital dashboard and patient management pages.
        Files:
        - `hospital-insurance-web/src/pages/hospital/DashboardPage.tsx` – stats: today's appointments, active patients, pending prescriptions; recent appointments table; uses Recharts `BarChart` for weekly appointment volume
        - `hospital-insurance-web/src/pages/hospital/PatientsPage.tsx` – searchable/filterable patient list; click through to patient detail
        - `hospital-insurance-web/src/pages/hospital/PatientDetailPage.tsx` – full patient profile, symptom history, appointment history, prescriptions, active medications
        - `hospital-insurance-web/src/pages/hospital/AppointmentsPage.tsx` – list of appointments with status filter; confirm/cancel actions
        - `hospital-insurance-web/src/pages/hospital/AppointmentDetailPage.tsx` – appointment info, linked prescription upload
        - `hospital-insurance-web/src/api/hospitalApi.ts` – typed API functions for all hospital endpoints
        Verify: `npm run build` succeeds; pages render with mock data while API is unavailable (graceful loading/error states).

- [ ] 33. Implement the shared OCR document upload component and prescription management.
        Files:
        - `hospital-insurance-web/src/components/ocr/DocumentUpload.tsx` – drag-and-drop + file picker; validates PNG/JPEG/PDF ≤ 10 MB client-side before upload; shows upload progress
        - `hospital-insurance-web/src/components/ocr/OCRResultViewer.tsx` – displays extracted text; highlights uncertain words (confidence < 60) in amber; each uncertain field has an inline edit input; "Confirm and Save" button disabled until all uncertain fields are resolved
        - `hospital-insurance-web/src/pages/hospital/PrescriptionUploadPage.tsx` – selects patient from dropdown, uploads prescription image/PDF, calls `/api/ocr/upload`, passes result to OCRResultViewer, on confirmation calls `/api/prescriptions`
        Verify: `npm run build` succeeds; DocumentUpload renders and validates file types.

- [ ] 34. Implement Insurance website pages.
        Files:
        - `hospital-insurance-web/src/pages/insurance/DashboardPage.tsx` – stats: submitted claims, under-review, approved, rejected; Recharts `PieChart` for claim status distribution
        - `hospital-insurance-web/src/pages/insurance/ClaimsPage.tsx` – paginated claims list with status filter and search; click through to detail
        - `hospital-insurance-web/src/pages/insurance/ClaimDetailPage.tsx` – claim info, patient info, linked appointment/prescription, uploaded documents with OCR text viewer, approve/reject action buttons with reason input
        - `hospital-insurance-web/src/pages/insurance/ClaimDocumentUpload.tsx` – OCR-enabled document upload for insurance claim supporting documents
        - `hospital-insurance-web/src/pages/insurance/PoliciesPage.tsx` – list of patient insurance policies managed by this company
        - `hospital-insurance-web/src/api/insuranceApi.ts` – typed API functions for all insurance endpoints
        Verify: `npm run build` succeeds.

- [ ] 35. Implement notifications panel (shared between hospital and insurance).
        Files:
        - `hospital-insurance-web/src/components/notifications/NotificationPanel.tsx` – slide-in panel triggered from TopBar bell; lists unread notifications with mark-read action; calls `/api/notifications`
        - `hospital-insurance-web/src/hooks/useNotifications.ts` – polls `/api/notifications` every 30 seconds; exposes `unreadCount`
        Verify: `npm run build` succeeds.

---

## Phase 6 – Flutter Patient Mobile Application

- [ ] 36. Implement app theme, routing, and root structure.
        Files:
        - `patient-app/lib/app/theme.dart` – `AppTheme.lightTheme`: `ColorScheme.fromSeed(seedColor: Color(0xFF0EA5E9))`, M3 typography, card shape (12px radius), input decoration theme
        - `patient-app/lib/app/app.dart` – `MaterialApp.router` with `GoRouter`; routes: `/splash`, `/login`, `/register`, `/home`, `/symptoms/new`, `/symptoms/history`, `/appointments`, `/appointments/:id`, `/prescriptions`, `/medications`, `/insurance`, `/journey`
        - `patient-app/lib/core/constants/app_constants.dart` – `kApiBaseUrl = 'http://10.0.2.2:8000'` (Android emulator host), route name constants
        - `patient-app/lib/main.dart` – initialises `ProviderScope` (Riverpod), calls `runApp(TheApp())`
        Verify: `flutter run` launches to SplashScreen without crash.

- [ ] 37. Implement Dio API client and authentication state.
        Files:
        - `patient-app/lib/core/api/dio_client.dart` – `DioClient` singleton; `BaseOptions(baseUrl: kApiBaseUrl)`; `InterceptorsWrapper` that injects `Authorization: Bearer` from secure storage; on 401 clears token and navigates to login
        - `patient-app/lib/core/api/api_exception.dart` – `ApiException(message, statusCode)` parsed from DioError
        - `patient-app/lib/features/auth/providers/auth_provider.dart` – Riverpod `StateNotifierProvider<AuthNotifier, AuthState>`; `AuthState` has user, token, isLoading, error; methods: login, register, logout
        - `patient-app/lib/features/auth/repositories/auth_repository.dart` – calls `/api/auth/login`, `/api/auth/register`, `/api/auth/me`; persists token in `flutter_secure_storage`
        Verify: `flutter test test/auth_test.dart` passes (mock Dio responses).

- [ ] 38. Implement auth screens: splash, login, register.
        Files:
        - `patient-app/lib/features/auth/screens/splash_screen.dart` – checks stored token; if valid navigates to home, else to login; 1.5s display
        - `patient-app/lib/features/auth/screens/login_screen.dart` – email + password fields, login button, link to register; Material 3 styling
        - `patient-app/lib/features/auth/screens/register_screen.dart` – name, email, password, DOB, phone, gender selector; validates all fields; on success navigates to login
        Verify: `flutter test test/auth_screens_test.dart` passes widget tests for form validation.

- [ ] 39. Implement home dashboard screen.
        Files:
        - `patient-app/lib/features/journey/screens/home_screen.dart` – greeting with patient name; journey phase card; quick-action buttons: Report Symptoms, My Appointments, My Medications, My Insurance; recent notifications list
        - `patient-app/lib/features/journey/providers/journey_provider.dart` – fetches `/api/journey/my`; exposes current phase and context
        Verify: `flutter run` shows home screen after login; journey card renders.

- [ ] 40. Implement symptom reporting with voice input.
        Files:
        - `patient-app/lib/features/symptoms/screens/symptom_report_screen.dart` – text input for symptom description; severity slider (1–10); language selector (English / Tamil); microphone button for voice; submit button calls `/api/symptoms`; on success shows analysis result card
        - `patient-app/lib/features/symptoms/widgets/voice_input_widget.dart` – uses `speech_to_text` plugin; shows listening animation; `localeId` set from language selection (`en_IN` or `ta_IN`); if locale unavailable shows error SnackBar and falls back to text input
        - `patient-app/lib/features/symptoms/providers/symptom_provider.dart` – `StateNotifierProvider`; submit symptom, fetch history
        - `patient-app/lib/features/symptoms/screens/symptom_history_screen.dart` – paginated list of past symptom reports with AI analysis summaries
        Verify: `flutter test test/symptom_test.dart` passes; symptom form validates empty input.

- [ ] 41. Implement appointments screens.
        Files:
        - `patient-app/lib/features/appointments/screens/appointments_screen.dart` – list of patient's appointments grouped by upcoming/past; each item shows doctor name, date, status badge
        - `patient-app/lib/features/appointments/screens/appointment_detail_screen.dart` – appointment details; cancel button (pending appointments only); link to associated prescription if exists
        - `patient-app/lib/features/appointments/providers/appointment_provider.dart`
        Verify: `flutter test test/appointments_test.dart` passes widget test for list rendering.

- [ ] 42. Implement prescriptions and OCR screens.
        Files:
        - `patient-app/lib/features/prescriptions/screens/prescriptions_screen.dart` – list of prescriptions with verification status badge
        - `patient-app/lib/features/prescriptions/screens/prescription_detail_screen.dart` – raw OCR text, structured medication data, confidence indicator; uncertain fields highlighted in amber
        - `patient-app/lib/features/prescriptions/widgets/ocr_result_widget.dart` – displays OCR result with uncertain field highlighting; editable fields for corrections
        - `patient-app/lib/features/prescriptions/providers/prescription_provider.dart`
        Verify: `flutter test test/prescriptions_test.dart` passes.

- [ ] 43. Implement medication schedule and adherence screens.
        Files:
        - `patient-app/lib/features/medications/screens/medications_screen.dart` – list of active medication schedules; shows next dose time prominently; "Mark as Taken" button per schedule
        - `patient-app/lib/features/medications/screens/medication_detail_screen.dart` – full schedule details; adherence history calendar view
        - `patient-app/lib/features/medications/providers/medication_provider.dart`
        - `patient-app/lib/features/medications/services/notification_scheduler.dart` – uses `flutter_local_notifications` to schedule daily reminders; calls `flutterLocalNotificationsPlugin.zonedSchedule` for each active dose
        Verify: `flutter test test/medications_test.dart` passes; notification scheduled for a sample schedule.

- [ ] 44. Implement insurance screens.
        Files:
        - `patient-app/lib/features/insurance/screens/insurance_screen.dart` – shows active policy details; list of past claims with status badges
        - `patient-app/lib/features/insurance/screens/claim_detail_screen.dart` – claim amount, status, timeline of status changes
        - `patient-app/lib/features/insurance/providers/insurance_provider.dart`
        Verify: `flutter test test/insurance_test.dart` passes.

- [ ] 45. Implement push notification handler and profile screen.
        Files:
        - `patient-app/lib/core/notifications/notification_service.dart` – initialises `flutter_local_notifications`; `showNotification(title, body)` and `scheduleNotification(...)` helpers; polls backend every 60 seconds for new unread notifications and shows them locally
        - `patient-app/lib/features/profile/screens/profile_screen.dart` – displays patient profile; edit name, phone, allergies; logout button
        Verify: `flutter test test/notifications_test.dart` passes.

- [ ] 46. Update `pubspec.yaml` with all dependencies.
        File: `patient-app/pubspec.yaml`
        Dependencies:
        - flutter_riverpod: ^2.5.1
        - go_router: ^13.0.0
        - dio: ^5.4.3
        - flutter_secure_storage: ^9.2.2
        - speech_to_text: ^6.6.2
        - flutter_local_notifications: ^17.2.1
        - image_picker: ^1.1.2
        - file_picker: ^8.0.7
        - permission_handler: ^11.3.1
        - intl: ^0.19.0
        - cached_network_image: ^3.3.1
        Verify: `flutter pub get` succeeds; `flutter build apk --debug` completes.

---

## Phase 7 – Test Suite

- [ ] 47. Implement backend test infrastructure.
        Files:
        - `backend/tests/__init__.py`
        - `backend/tests/conftest.py` – pytest fixtures: `async_client` (FastAPI TestClient via `httpx.AsyncClient`), `db_session` (in-memory SQLite for tests), `auth_headers(role)` returns valid JWT headers for each role, `mock_llm` patches `app.agents.llm.get_llm` with a fixture that returns structured mock responses
        - `backend/pytest.ini` – `asyncio_mode = auto`, `testpaths = tests`
        Verify: `pytest backend/tests/ -v` collects tests without import errors.

- [ ] 48. Implement unit tests for security, OCR, and agents.
        Files:
        - `backend/tests/test_security.py` – test password hash/verify, JWT encode/decode, RBAC dependency rejection
        - `backend/tests/test_ocr.py` – test image preprocessing, text extraction with a bundled sample image (`tests/fixtures/sample_prescription.png`), PDF conversion, file validation rejection for bad extension and oversize
        - `backend/tests/test_agents.py` – test each agent (symptom, prescription, medication, insurance, journey orchestrator) with mocked LLM; assert output conforms to Pydantic output model
        Verify: `pytest backend/tests/test_security.py backend/tests/test_ocr.py backend/tests/test_agents.py -v` all pass.

- [ ] 49. Implement integration tests for all API routers.
        Files:
        - `backend/tests/test_auth.py` – register, duplicate email, login, /me
        - `backend/tests/test_patients.py` – create profile, get own profile, forbidden access to other patient
        - `backend/tests/test_symptoms.py` – create symptom, get history
        - `backend/tests/test_appointments.py` – create, list, update status, cancel
        - `backend/tests/test_prescriptions.py` – create with OCR data, verify, list by patient
        - `backend/tests/test_medications.py` – create schedule, record adherence, list schedules
        - `backend/tests/test_insurance.py` – submit claim, update status, list claims
        - `backend/tests/test_notifications.py` – create, list unread, mark read
        - `backend/tests/test_journey.py` – get journey state, advance phase, run orchestrator
        Verify: `pytest backend/tests/ -v` all pass with ≥ 80% coverage reported by `pytest --cov=app`.

---

## Cross-cutting implementation notes for the coder

1. **Environment variables**: every component reads from `.env` via `pydantic-settings` (backend) or `import.meta.env` (web) or `app_constants.dart` (Flutter). Never hardcode secrets.
2. **Error handling**: all FastAPI endpoints return structured JSON errors `{"detail": "..."}`. All React pages show inline error messages, never raw exception text. All Flutter screens show user-friendly SnackBar/dialog errors.
3. **Loading states**: every async operation shows a loading indicator. Buttons disable during in-flight requests.
4. **OCR confidence**: words/fields with confidence below 60 are always highlighted in amber and require manual review before saving. The system never silently assumes OCR output is correct.
5. **Voice input fallback**: if `speech_to_text` cannot initialise the requested locale, the microphone button shows an error and the text field remains usable.
6. **RBAC consistency**: the backend enforces RBAC on every route. The frontend hides role-inappropriate navigation items but does not rely on that as a security boundary.
7. **Local-only**: no cloud calls except the Groq API (LLM inference). Database, storage, auth, and OCR are all localhost.
8. **Supabase local ports**: PostgreSQL on 54322, Supabase Studio on 54323, API on 54321. Backend `DATABASE_URL` connects to `postgresql://postgres:postgres@localhost:54322/postgres`.
9. **File storage**: uploaded files (OCR documents) are stored to `backend/uploads/` (the `UPLOAD_DIR` env var). Supabase Storage buckets are used for patient profile photos only.
10. **Flutter Android**: `android/app/src/main/AndroidManifest.xml` requires `INTERNET`, `RECORD_AUDIO`, `READ_EXTERNAL_STORAGE`, `WRITE_EXTERNAL_STORAGE` permissions. `android/app/build.gradle` `minSdkVersion 21`.
