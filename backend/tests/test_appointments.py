"""Integration tests for /api/appointments routes."""

import pytest


async def _register(client, email, role="patient"):
    payload = {"email": email, "password": "pass1234", "role": role}
    if role in ("hospital_staff", "insurance_staff", "doctor"):
        payload["organization_name"] = f"Org {email}"
        payload["registration_number"] = f"REG-{email}"
    resp = await client.post("/api/auth/register", json=payload)
    assert resp.status_code == 201
    return resp.json()["access_token"]


@pytest.mark.asyncio
async def test_create_appointment(async_client):
    token = await _register(async_client, "appt1@example.com")
    resp = await async_client.post(
        "/api/appointments",
        json={"reason": "Routine checkup"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["reason"] == "Routine checkup"
    assert body["status"] == "pending"


@pytest.mark.asyncio
async def test_my_appointments_returns_list(async_client):
    token = await _register(async_client, "appt2@example.com")
    await async_client.post(
        "/api/appointments",
        json={"reason": "Follow up"},
        headers={"Authorization": f"Bearer {token}"},
    )
    resp = await async_client.get(
        "/api/appointments/my",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_cancel_own_appointment(async_client):
    token = await _register(async_client, "appt3@example.com")
    create_resp = await async_client.post(
        "/api/appointments",
        json={"reason": "To cancel"},
        headers={"Authorization": f"Bearer {token}"},
    )
    appt_id = create_resp.json()["id"]
    del_resp = await async_client.delete(
        f"/api/appointments/{appt_id}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert del_resp.status_code == 204


@pytest.mark.asyncio
async def test_non_patient_cannot_create_appointment(async_client):
    token = await _register(async_client, "staffappt@example.com", "hospital_staff")
    resp = await async_client.post(
        "/api/appointments",
        json={"reason": "Should fail"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403
