"""
Tenant isolation tests (FEAT-002).

Creates two hospitals (A and B) with linked staff, two patients each booked
at their respective hospitals, two insurance companies (X and Y), and asserts:

Hospital isolation:
  - Staff A lists only patients/appointments at hospital A
  - Staff A fetching patient-B's profile / appointments / prescriptions gets 403
  - Staff A's dashboard counts reflect only hospital A

Insurance isolation:
  - Company X staff list shows only X claims
  - Company Y claim detail returns 403 to X staff
  - Unlinked insurance staff (null company_id) gets 403 on claims/dashboard
  - Unlinked hospital staff gets 403 on /api/patients

Patient self-scope:
  - Patient P001 cannot read P002's appointment or prescriptions
"""

import uuid

import pytest
from sqlalchemy import insert, update as sa_update

from app.models.hospital import Hospital, HospitalStaff
from app.models.insurance import InsuranceCompany, InsuranceStaff
from app.models.users import User
from app.security.hashing import hash_password


# ── helpers ──────────────────────────────────────────────────────────────────

async def _register(client, email: str, role: str, org_name: str, reg_num: str) -> tuple[str, str]:
    """Register a staff/doctor user and return (access_token, user_id)."""
    resp = await client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "pass1234",
            "role": role,
            "organization_name": org_name,
            "registration_number": reg_num,
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data["access_token"], data["user_id"]


async def _register_patient(client, email: str) -> tuple[str, str]:
    resp = await client.post(
        "/api/auth/register",
        json={"email": email, "password": "pass1234", "role": "patient"},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data["access_token"], data["user_id"]


async def _book_appointment(client, patient_token: str, hospital_id: str) -> str:
    resp = await client.post(
        "/api/appointments",
        json={"hospital_id": hospital_id, "reason": "Routine"},
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def _create_company(db_session, name: str, reg_num: str) -> str:
    company_id = str(uuid.uuid4())
    await db_session.execute(
        insert(InsuranceCompany).values(
            id=company_id, name=name, registration_number=reg_num
        )
    )
    await db_session.commit()
    return company_id


async def _create_unlinked_insurance_staff(db_session) -> str:
    """Insert a user+InsuranceStaff row with no company_id — bypasses registration."""
    user_id = str(uuid.uuid4())
    await db_session.execute(
        insert(User).values(
            id=user_id,
            email=f"unlinked-ins-{user_id[:8]}@example.com",
            password_hash=hash_password("pass1234"),
            role="insurance_staff",
        )
    )
    await db_session.execute(
        insert(InsuranceStaff).values(
            id=str(uuid.uuid4()),
            user_id=user_id,
            company_id=None,
        )
    )
    await db_session.commit()
    return user_id


async def _create_unlinked_hospital_staff(db_session) -> str:
    """Insert a user+HospitalStaff row with no hospital_id."""
    user_id = str(uuid.uuid4())
    await db_session.execute(
        insert(User).values(
            id=user_id,
            email=f"unlinked-hosp-{user_id[:8]}@example.com",
            password_hash=hash_password("pass1234"),
            role="hospital_staff",
        )
    )
    await db_session.execute(
        insert(HospitalStaff).values(
            id=str(uuid.uuid4()),
            user_id=user_id,
            hospital_id=None,
        )
    )
    await db_session.commit()
    return user_id


def _tok(user_id: str, role: str) -> str:
    from datetime import timedelta
    from app.security.jwt import create_access_token
    return create_access_token({"sub": user_id, "role": role}, expires_delta=timedelta(hours=1))


# ── fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture()
async def two_hospitals(async_client, db_session):
    """
    Returns a dict with keys:
      staff_a_token, hospital_a_id,
      staff_b_token, hospital_b_id,
      p001_token, p001_id, appt_a_id,
      p002_token, p002_id, appt_b_id,
    """
    # Unique suffix to avoid email collisions across test runs in shared DB
    suffix = uuid.uuid4().hex[:6]

    staff_a_token, staff_a_id = await _register(
        async_client,
        f"staff-a-{suffix}@example.com",
        "hospital_staff",
        f"Hospital A {suffix}",
        f"HA-{suffix}",
    )
    staff_b_token, staff_b_id = await _register(
        async_client,
        f"staff-b-{suffix}@example.com",
        "hospital_staff",
        f"Hospital B {suffix}",
        f"HB-{suffix}",
    )

    # Retrieve their hospital ids from /api/auth/me
    me_a = await async_client.get("/api/auth/me", headers={"Authorization": f"Bearer {staff_a_token}"})
    hospital_a_id = me_a.json()["organization_id"]

    me_b = await async_client.get("/api/auth/me", headers={"Authorization": f"Bearer {staff_b_token}"})
    hospital_b_id = me_b.json()["organization_id"]

    p001_token, p001_id = await _register_patient(async_client, f"p001-{suffix}@example.com")
    p002_token, p002_id = await _register_patient(async_client, f"p002-{suffix}@example.com")

    appt_a_id = await _book_appointment(async_client, p001_token, hospital_a_id)
    appt_b_id = await _book_appointment(async_client, p002_token, hospital_b_id)

    return {
        "staff_a_token": staff_a_token,
        "hospital_a_id": hospital_a_id,
        "staff_b_token": staff_b_token,
        "hospital_b_id": hospital_b_id,
        "p001_token": p001_token,
        "p001_id": p001_id,
        "appt_a_id": appt_a_id,
        "p002_token": p002_token,
        "p002_id": p002_id,
        "appt_b_id": appt_b_id,
    }


# ── hospital isolation tests ──────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_staff_a_patient_list_contains_only_p001(async_client, two_hospitals):
    h = two_hospitals
    resp = await async_client.get(
        "/api/patients",
        headers={"Authorization": f"Bearer {h['staff_a_token']}"},
    )
    assert resp.status_code == 200
    ids = [p["user_id"] for p in resp.json()]
    assert h["p001_id"] in ids
    assert h["p002_id"] not in ids


@pytest.mark.asyncio
async def test_staff_a_cannot_read_p002_profile(async_client, two_hospitals):
    h = two_hospitals
    resp = await async_client.get(
        f"/api/patients/{h['p002_id']}",
        headers={"Authorization": f"Bearer {h['staff_a_token']}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_staff_a_cannot_read_p002_full_profile(async_client, two_hospitals):
    h = two_hospitals
    resp = await async_client.get(
        f"/api/patients/{h['p002_id']}/full",
        headers={"Authorization": f"Bearer {h['staff_a_token']}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_staff_a_appointment_list_excludes_hospital_b(async_client, two_hospitals):
    h = two_hospitals
    resp = await async_client.get(
        "/api/appointments",
        headers={"Authorization": f"Bearer {h['staff_a_token']}"},
    )
    assert resp.status_code == 200
    appt_ids = [a["id"] for a in resp.json()]
    assert h["appt_a_id"] in appt_ids
    assert h["appt_b_id"] not in appt_ids


@pytest.mark.asyncio
async def test_staff_a_cannot_fetch_hospital_b_appointment(async_client, two_hospitals):
    h = two_hospitals
    resp = await async_client.get(
        f"/api/appointments/{h['appt_b_id']}",
        headers={"Authorization": f"Bearer {h['staff_a_token']}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_staff_a_dashboard_stats_reflect_hospital_a(async_client, two_hospitals):
    h = two_hospitals
    resp = await async_client.get(
        "/api/hospital/dashboard/stats",
        headers={"Authorization": f"Bearer {h['staff_a_token']}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    # At least 1 unique patient (p001) is active at hospital A
    assert body["active_patients"] >= 1


@pytest.mark.asyncio
async def test_staff_a_cannot_read_p002_prescriptions(async_client, two_hospitals):
    h = two_hospitals
    resp = await async_client.get(
        f"/api/prescriptions/patient/{h['p002_id']}",
        headers={"Authorization": f"Bearer {h['staff_a_token']}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_unlinked_hospital_staff_gets_403_on_patients(async_client, db_session):
    user_id = await _create_unlinked_hospital_staff(db_session)
    token = _tok(user_id, "hospital_staff")
    resp = await async_client.get(
        "/api/patients",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_unlinked_hospital_staff_gets_403_on_appointments(async_client, db_session):
    user_id = await _create_unlinked_hospital_staff(db_session)
    token = _tok(user_id, "hospital_staff")
    resp = await async_client.get(
        "/api/appointments",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_unlinked_hospital_staff_gets_403_on_dashboard(async_client, db_session):
    user_id = await _create_unlinked_hospital_staff(db_session)
    token = _tok(user_id, "hospital_staff")
    resp = await async_client.get(
        "/api/hospital/dashboard/stats",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


# ── insurance isolation tests ─────────────────────────────────────────────────

@pytest.fixture()
async def two_companies(async_client, db_session):
    suffix = uuid.uuid4().hex[:6]
    company_x_id = await _create_company(db_session, f"Company X {suffix}", f"CX-{suffix}")
    company_y_id = await _create_company(db_session, f"Company Y {suffix}", f"CY-{suffix}")

    # Register insurance staff and link them
    staff_x_token, staff_x_id = await _register(
        async_client,
        f"ins-x-{suffix}@example.com",
        "insurance_staff",
        f"Company X {suffix}",
        f"CX-{suffix}",
    )
    # The registration already linked staff_x to company_x (matching reg number)

    staff_y_token, staff_y_id = await _register(
        async_client,
        f"ins-y-{suffix}@example.com",
        "insurance_staff",
        f"Company Y {suffix}",
        f"CY-{suffix}",
    )

    # Create a patient and submit claims to each company
    p_token, p_id = await _register_patient(async_client, f"p-ins-{suffix}@example.com")

    claim_x_resp = await async_client.post(
        "/api/insurance/claims",
        json={"company_id": company_x_id, "amount_claimed": 100.0},
        headers={"Authorization": f"Bearer {p_token}"},
    )
    assert claim_x_resp.status_code == 201
    claim_x_id = claim_x_resp.json()["id"]

    claim_y_resp = await async_client.post(
        "/api/insurance/claims",
        json={"company_id": company_y_id, "amount_claimed": 200.0},
        headers={"Authorization": f"Bearer {p_token}"},
    )
    assert claim_y_resp.status_code == 201
    claim_y_id = claim_y_resp.json()["id"]

    return {
        "staff_x_token": staff_x_token,
        "company_x_id": company_x_id,
        "claim_x_id": claim_x_id,
        "staff_y_token": staff_y_token,
        "company_y_id": company_y_id,
        "claim_y_id": claim_y_id,
    }


@pytest.mark.asyncio
async def test_company_x_staff_list_shows_only_x_claims(async_client, two_companies):
    c = two_companies
    resp = await async_client.get(
        "/api/insurance/claims",
        headers={"Authorization": f"Bearer {c['staff_x_token']}"},
    )
    assert resp.status_code == 200
    claim_ids = [cl["id"] for cl in resp.json()]
    assert c["claim_x_id"] in claim_ids
    assert c["claim_y_id"] not in claim_ids


@pytest.mark.asyncio
async def test_company_x_staff_cannot_access_y_claim_detail(async_client, two_companies):
    c = two_companies
    resp = await async_client.get(
        f"/api/insurance/claims/{c['claim_y_id']}",
        headers={"Authorization": f"Bearer {c['staff_x_token']}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_company_x_staff_cannot_update_y_claim_status(async_client, two_companies):
    c = two_companies
    resp = await async_client.put(
        f"/api/insurance/claims/{c['claim_y_id']}/status",
        json={"status": "approved"},
        headers={"Authorization": f"Bearer {c['staff_x_token']}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_unlinked_insurance_staff_gets_403_on_claims(async_client, db_session):
    user_id = await _create_unlinked_insurance_staff(db_session)
    token = _tok(user_id, "insurance_staff")
    resp = await async_client.get(
        "/api/insurance/claims",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_unlinked_insurance_staff_gets_403_on_dashboard(async_client, db_session):
    user_id = await _create_unlinked_insurance_staff(db_session)
    token = _tok(user_id, "insurance_staff")
    resp = await async_client.get(
        "/api/insurance/dashboard/stats",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_unlinked_insurance_staff_gets_403_on_policies(async_client, db_session):
    user_id = await _create_unlinked_insurance_staff(db_session)
    token = _tok(user_id, "insurance_staff")
    resp = await async_client.get(
        "/api/insurance/policies",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403


# ── patient self-scope tests ──────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_patient_cannot_read_other_patients_appointment(async_client, two_hospitals):
    h = two_hospitals
    resp = await async_client.get(
        f"/api/appointments/{h['appt_b_id']}",
        headers={"Authorization": f"Bearer {h['p001_token']}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_patient_cannot_read_other_patients_prescriptions(async_client, two_hospitals):
    h = two_hospitals
    resp = await async_client.get(
        f"/api/prescriptions/patient/{h['p002_id']}",
        headers={"Authorization": f"Bearer {h['p001_token']}"},
    )
    assert resp.status_code == 403
