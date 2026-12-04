# THE CURE – Architecture

## System Overview

THE CURE is a healthcare coordination platform built from four independent components:

| Component | Stack | Dev Port |
|-----------|-------|----------|
| Backend API | Python 3.11 / FastAPI / SQLAlchemy 2 / asyncpg | 8000 |
| Hospital & Insurance Web | React 18 / TypeScript / Vite / Tailwind CSS | 5173 |
| Patient Mobile App | Flutter (Android) | — (connects to 10.0.2.2:8000) |
| PostgreSQL (Supabase local) | postgres:16 via Docker | 54322 |

The backend is the only component that talks directly to the database. The web portal and mobile app communicate exclusively through the REST API.

## Request Flow

```
Browser / Flutter app
      │
      │  HTTPS (Authorization: Bearer <JWT>)
      ▼
FastAPI routers  (app/routers/)
      │
      ├── auth dependency (get_current_user)
      │       decodes JWT → looks up users row
      │
      ├── RBAC dependency (require_role)
      │       checks user.role against allowed roles
      │
      ├── Tenant dependency (require_hospital_context / require_insurance_context)
      │       resolves org id from hospital_staff / doctor / insurance_staff row
      │       never reads org id from request parameters – 403 when linkage is absent
      │
      └── service layer  (app/services/)
              SQLAlchemy async queries against PostgreSQL
              LangGraph AI agents (app/agents/) for symptom analysis and journey orchestration
```

## Auth and RBAC

JWT tokens are issued on login (`/api/auth/login`) and carry a single claim `sub` equal to `users.id`. The `get_current_user` dependency decodes the token and fetches the `User` row; it never trusts claims other than `sub`.

Role-based access control is enforced by `require_role` (`app/security/rbac.py`). Roles in the system:

- `patient` – submits symptoms, books appointments, manages own prescriptions and claims
- `hospital_staff` – manages appointments, patients, doctors, and prescriptions within their hospital
- `doctor` – manages own appointments and prescriptions within their hospital
- `insurance_staff` – manages claims and policies within their insurance company
- `admin` – reserved for internal tooling

## Tenant Scoping

The backend connects to PostgreSQL as a superuser that bypasses Supabase RLS. All multi-tenant isolation is enforced in the query layer via two FastAPI dependencies defined in `app/dependencies.py`:

### `require_hospital_context`

Used on every route that must be scoped to a hospital (hospital dashboard, patients, appointments, prescriptions, doctors). It:

1. Calls `get_current_user` to verify the JWT.
2. For `hospital_staff` roles, looks up `HospitalStaff.hospital_id` where `user_id` matches the authenticated user.
3. For `doctor` roles, looks up `Doctor.hospital_id` where `user_id` matches.
4. Returns a `HospitalContext(hospital_id, role)` dataclass.
5. Raises **403 "No hospital linkage for this account"** if the staff/doctor row is missing or its `hospital_id` is null.

All queries in the hospital router then filter by the resolved `hospital_id`. Cross-hospital access returns 403 (record exists) or 404 (record absent), never leaks data.

### `require_insurance_context`

Used on every insurance route that must be scoped to a company (dashboard, claims, documents, policies). It:

1. Calls `get_current_user`.
2. For `insurance_staff` roles, looks up `InsuranceStaff.company_id` where `user_id` matches.
3. Returns an `InsuranceContext(company_id, role)` dataclass.
4. Raises **403 "No insurance company linkage for this account"** when the row is missing or `company_id` is null.

Claims belonging to a different company return 403 on detail/update routes and are absent from list responses.

## LangGraph Agents

The backend includes two LangGraph agents:

- **Symptom Analysis Agent** (`app/agents/symptom_agent.py`): uses Groq LLM to assess symptom severity and recommend actions.
- **Journey Orchestrator** (`app/agents/journey_orchestrator.py`): manages the patient care journey through phases: symptom reporting → appointment scheduling → prescription processing → medication monitoring → insurance coordination → completed.

Both agents are invoked asynchronously by their respective service layers and never interact with the database directly.

## Service Port Map

| Service | Port | Protocol |
|---------|------|----------|
| FastAPI backend | 8000 | HTTP |
| React web portal (dev) | 5173 | HTTP |
| PostgreSQL (Docker / Supabase local) | 54322 | TCP |
| Supabase Studio | 54323 | HTTP |
| Supabase API | 54321 | HTTP |
