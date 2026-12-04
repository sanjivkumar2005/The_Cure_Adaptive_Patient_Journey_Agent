"""Integration tests for /api/insurance routes."""

import pytest
from sqlalchemy import insert
from app.models.insurance import InsuranceCompany


async def _register(client, email, role="patient"):
    payload = {"email": email, "password": "pass1234", "role": role}
    if role in ("hospital_staff", "insurance_staff", "doctor"):
        payload["organization_name"] = f"Org {email}"
        payload["registration_number"] = f"REG-{email}"
    resp = await client.post("/api/auth/register", json=payload)
    assert resp.status_code == 201
    return resp.json()["access_token"], resp.json()["user_id"]


async def _create_company(db_session) -> str:
    """Insert a dummy insurance company directly into DB and return its id."""
    import uuid
    company_id = str(uuid.uuid4())
    await db_session.execute(
        insert(InsuranceCompany).values(
            id=company_id,
            name="Test Insurance Co",
            registration_number=f"REG-{company_id[:8]}",
        )
    )
    await db_session.commit()
    return company_id


@pytest.mark.asyncio
async def test_my_policies_returns_list(async_client):
    token, _ = await _register(async_client, "ins1@example.com")
    resp = await async_client.get(
        "/api/insurance/policies/my",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_submit_claim(async_client, db_session):
    token, _ = await _register(async_client, "ins2@example.com")
    company_id = await _create_company(db_session)
    resp = await async_client.post(
        "/api/insurance/claims",
        json={"company_id": company_id, "amount_claimed": 500.0},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["amount_claimed"] == 500.0
    assert body["status"] == "pending"


@pytest.mark.asyncio
async def test_my_claims_returns_list(async_client, db_session):
    token, _ = await _register(async_client, "ins3@example.com")
    company_id = await _create_company(db_session)
    await async_client.post(
        "/api/insurance/claims",
        json={"company_id": company_id, "amount_claimed": 200.0},
        headers={"Authorization": f"Bearer {token}"},
    )
    resp = await async_client.get(
        "/api/insurance/claims/my",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_non_patient_cannot_submit_claim(async_client):
    token, _ = await _register(async_client, "insstaff@example.com", "hospital_staff")
    resp = await async_client.post(
        "/api/insurance/claims",
        json={"company_id": "fake-id", "amount_claimed": 100.0},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403
