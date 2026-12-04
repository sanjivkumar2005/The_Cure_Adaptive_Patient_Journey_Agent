"""Integration tests for /api/journey routes."""

import pytest


async def _register(client, email, role="patient"):
    payload = {"email": email, "password": "pass1234", "role": role}
    if role in ("hospital_staff", "insurance_staff", "doctor"):
        payload["organization_name"] = f"Org {email}"
        payload["registration_number"] = f"REG-{email}"
    resp = await client.post("/api/auth/register", json=payload)
    assert resp.status_code == 201
    return resp.json()["access_token"], resp.json()["user_id"]


@pytest.mark.asyncio
async def test_get_my_journey_creates_state(async_client):
    token, _ = await _register(async_client, "jrn1@example.com")
    resp = await async_client.get(
        "/api/journey/my",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["current_phase"] == "intake"


@pytest.mark.asyncio
async def test_advance_phase(async_client):
    token, _ = await _register(async_client, "jrn2@example.com")
    resp = await async_client.put(
        "/api/journey/phase",
        json={"phase": "symptom_assessment"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["current_phase"] == "symptom_assessment"


@pytest.mark.asyncio
async def test_run_journey_accepted(async_client):
    token, _ = await _register(async_client, "jrn3@example.com")
    resp = await async_client.post(
        "/api/journey/run",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 202


@pytest.mark.asyncio
async def test_non_patient_cannot_get_journey(async_client):
    token, _ = await _register(async_client, "jrnstaff@example.com", "hospital_staff")
    resp = await async_client.get(
        "/api/journey/my",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403
