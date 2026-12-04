"""Integration tests for /api/symptoms routes."""

import pytest


async def _register_patient(client, email):
    resp = await client.post(
        "/api/auth/register",
        json={"email": email, "password": "pass1234", "role": "patient"},
    )
    assert resp.status_code == 201
    return resp.json()["access_token"]


@pytest.mark.asyncio
async def test_report_symptom_happy_path(async_client):
    token = await _register_patient(async_client, "sym1@example.com")
    resp = await async_client.post(
        "/api/symptoms",
        json={"description": "Headache and fever", "severity": 5},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["description"] == "Headache and fever"
    assert body["severity"] == 5


@pytest.mark.asyncio
async def test_my_history_returns_list(async_client):
    token = await _register_patient(async_client, "sym2@example.com")
    await async_client.post(
        "/api/symptoms",
        json={"description": "Cough"},
        headers={"Authorization": f"Bearer {token}"},
    )
    resp = await async_client.get(
        "/api/symptoms/my-history",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_non_patient_cannot_report_symptom(async_client):
    reg = await async_client.post(
        "/api/auth/register",
        json={
            "email": "staffsym@example.com",
            "password": "pass",
            "role": "hospital_staff",
            "organization_name": "Org staffsym@example.com",
            "registration_number": "REG-staffsym@example.com",
        },
    )
    token = reg.json()["access_token"]
    resp = await async_client.post(
        "/api/symptoms",
        json={"description": "Should fail"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403
