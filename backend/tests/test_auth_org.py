"""Tests for org-linked staff registration and enriched auth identity (FEAT-001)."""

import pytest
from sqlalchemy import func, select

from app.models.hospital import Hospital, HospitalStaff, Doctor
from app.models.insurance import InsuranceCompany, InsuranceStaff
from app.models.users import User


async def _get_user(db_session, email: str) -> User:
    result = await db_session.execute(select(User).where(User.email == email))
    return result.scalar_one()


HOSPITAL_PAYLOAD = {
    "organization_name": "City General Hospital",
    "registration_number": "HOSP-CGH-001",
    "address": "12 Main Street",
    "phone": "555-0100",
    "job_title": "Receptionist",
}

INSURANCE_PAYLOAD = {
    "organization_name": "SafeLife Insurance",
    "registration_number": "INS-SLI-001",
    "contact_email": "contact@safelife.example.com",
    "contact_phone": "555-0200",
    "job_title": "Claims Officer",
}


@pytest.mark.asyncio
async def test_hospital_staff_register_creates_linked_staff_row(async_client, db_session):
    resp = await async_client.post(
        "/api/auth/register",
        json={
            "email": "orghosp1@example.com",
            "password": "pass1234",
            "role": "hospital_staff",
            **HOSPITAL_PAYLOAD,
        },
    )
    assert resp.status_code == 201

    user = await _get_user(db_session, "orghosp1@example.com")
    result = await db_session.execute(
        select(HospitalStaff).where(HospitalStaff.user_id == user.id)
    )
    staff = result.scalar_one()
    assert staff.hospital_id is not None
    assert staff.job_title == "Receptionist"

    hospital_result = await db_session.execute(
        select(Hospital).where(Hospital.id == staff.hospital_id)
    )
    hospital = hospital_result.scalar_one()
    assert hospital.name == "City General Hospital"
    assert hospital.registration_number == "HOSP-CGH-001"


@pytest.mark.asyncio
async def test_hospital_staff_login_and_me_show_org(async_client):
    reg = await async_client.post(
        "/api/auth/register",
        json={
            "email": "orghosp2@example.com",
            "password": "pass1234",
            "role": "hospital_staff",
            **HOSPITAL_PAYLOAD,
        },
    )
    assert reg.status_code == 201
    body = reg.json()
    assert body["user"]["role"] == "hospital_staff"
    assert body["user"]["organization_id"] is not None
    assert body["user"]["organization_name"] == "City General Hospital"

    login_resp = await async_client.post(
        "/api/auth/login",
        json={"email": "orghosp2@example.com", "password": "pass1234"},
    )
    assert login_resp.status_code == 200
    user = login_resp.json()["user"]
    assert user["role"] == "hospital_staff"
    assert user["organization_id"] is not None
    assert user["organization_name"] == "City General Hospital"

    me_resp = await async_client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {login_resp.json()['access_token']}"},
    )
    assert me_resp.status_code == 200
    me = me_resp.json()
    assert me["role"] == "hospital_staff"
    assert me["organization_id"] == user["organization_id"]
    assert me["organization_name"] == "City General Hospital"
    assert me["job_title"] == "Receptionist"


@pytest.mark.asyncio
async def test_insurance_staff_register_creates_linked_staff_row(async_client, db_session):
    resp = await async_client.post(
        "/api/auth/register",
        json={
            "email": "orgins1@example.com",
            "password": "pass1234",
            "role": "insurance_staff",
            **INSURANCE_PAYLOAD,
        },
    )
    assert resp.status_code == 201

    user = await _get_user(db_session, "orgins1@example.com")
    result = await db_session.execute(
        select(InsuranceStaff).where(InsuranceStaff.user_id == user.id)
    )
    staff = result.scalar_one()
    assert staff.company_id is not None
    assert staff.job_title == "Claims Officer"

    company_result = await db_session.execute(
        select(InsuranceCompany).where(InsuranceCompany.id == staff.company_id)
    )
    company = company_result.scalar_one()
    assert company.name == "SafeLife Insurance"
    assert company.registration_number == "INS-SLI-001"


@pytest.mark.asyncio
async def test_insurance_staff_login_and_me_show_org(async_client):
    reg = await async_client.post(
        "/api/auth/register",
        json={
            "email": "orgins2@example.com",
            "password": "pass1234",
            "role": "insurance_staff",
            **INSURANCE_PAYLOAD,
        },
    )
    assert reg.status_code == 201
    assert reg.json()["user"]["organization_name"] == "SafeLife Insurance"

    login_resp = await async_client.post(
        "/api/auth/login",
        json={"email": "orgins2@example.com", "password": "pass1234"},
    )
    assert login_resp.status_code == 200
    user = login_resp.json()["user"]
    assert user["role"] == "insurance_staff"
    assert user["organization_id"] is not None
    assert user["organization_name"] == "SafeLife Insurance"

    me_resp = await async_client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {login_resp.json()['access_token']}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["organization_id"] == user["organization_id"]
    assert me_resp.json()["organization_name"] == "SafeLife Insurance"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "role", ["hospital_staff", "insurance_staff", "doctor"]
)
async def test_staff_registration_without_org_returns_400(async_client, role):
    resp = await async_client.post(
        "/api/auth/register",
        json={"email": f"noorg-{role}@example.com", "password": "pass1234", "role": role},
    )
    assert resp.status_code == 400
    assert "required" in resp.json()["detail"]


@pytest.mark.asyncio
async def test_doctor_registration_creates_linked_doctor_row(async_client, db_session):
    resp = await async_client.post(
        "/api/auth/register",
        json={
            "email": "orgdoc1@example.com",
            "password": "pass1234",
            "role": "doctor",
            "organization_name": "City General Hospital",
            "registration_number": "HOSP-CGH-001",
            "specialisation": "Cardiology",
            "license_number": "LIC-12345",
        },
    )
    assert resp.status_code == 201

    user = await _get_user(db_session, "orgdoc1@example.com")
    result = await db_session.execute(select(Doctor).where(Doctor.user_id == user.id))
    doctor = result.scalar_one()
    assert doctor.hospital_id is not None
    assert doctor.specialisation == "Cardiology"
    assert doctor.license_number == "LIC-12345"

    hospital_result = await db_session.execute(
        select(Hospital).where(Hospital.id == doctor.hospital_id)
    )
    hospital = hospital_result.scalar_one()
    assert hospital.registration_number == "HOSP-CGH-001"


@pytest.mark.asyncio
async def test_duplicate_registration_number_links_existing_org(async_client, db_session):
    first = await async_client.post(
        "/api/auth/register",
        json={
            "email": "dupehosp1@example.com",
            "password": "pass1234",
            "role": "hospital_staff",
            "organization_name": "Duplicate Test Hospital",
            "registration_number": "HOSP-DUP-001",
        },
    )
    assert first.status_code == 201

    second = await async_client.post(
        "/api/auth/register",
        json={
            "email": "dupehosp2@example.com",
            "password": "pass1234",
            "role": "hospital_staff",
            "organization_name": "Duplicate Test Hospital",
            "registration_number": "HOSP-DUP-001",
        },
    )
    assert second.status_code == 201

    count_result = await db_session.execute(
        select(func.count()).select_from(Hospital).where(
            Hospital.registration_number == "HOSP-DUP-001"
        )
    )
    assert count_result.scalar() == 1

    user1 = await _get_user(db_session, "dupehosp1@example.com")
    staff_result = await db_session.execute(
        select(HospitalStaff).where(HospitalStaff.user_id == user1.id)
    )
    staff1 = staff_result.scalar_one()
    user2 = await _get_user(db_session, "dupehosp2@example.com")
    staff_result2 = await db_session.execute(
        select(HospitalStaff).where(HospitalStaff.user_id == user2.id)
    )
    staff2 = staff_result2.scalar_one()
    assert staff1.hospital_id == staff2.hospital_id


@pytest.mark.asyncio
async def test_patient_registration_ignores_org_fields(async_client, db_session):
    resp = await async_client.post(
        "/api/auth/register",
        json={
            "email": "orgpatient1@example.com",
            "password": "pass1234",
            "role": "patient",
            "full_name": "Jane Doe",
            "organization_name": "Should Be Ignored",
            "registration_number": "IGNORE-001",
        },
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["user"]["role"] == "patient"
    assert body["user"]["organization_id"] is None
    assert body["user"]["full_name"] == "Jane Doe"

    me_resp = await async_client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["full_name"] == "Jane Doe"
