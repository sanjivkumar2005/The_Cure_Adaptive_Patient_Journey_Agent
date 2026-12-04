"""Integration tests for /api/medications routes."""

import pytest


async def _register(client, email, role="patient"):
    payload = {"email": email, "password": "pass1234", "role": role}
    if role in ("hospital_staff", "insurance_staff", "doctor"):
        payload["organization_name"] = f"Org {email}"
        payload["registration_number"] = f"REG-{email}"
    resp = await client.post("/api/auth/register", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    return data["access_token"], data["user_id"]


@pytest.mark.asyncio
async def test_create_medication_schedule(async_client):
    token, _ = await _register(async_client, "med1@example.com")
    resp = await async_client.post(
        "/api/medications/schedules",
        json={"medication_name": "Paracetamol", "dosage": "500mg", "frequency": "twice daily"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["medication_name"] == "Paracetamol"


@pytest.mark.asyncio
async def test_my_schedules_returns_list(async_client):
    token, _ = await _register(async_client, "med2@example.com")
    await async_client.post(
        "/api/medications/schedules",
        json={"medication_name": "Vitamin D"},
        headers={"Authorization": f"Bearer {token}"},
    )
    resp = await async_client.get(
        "/api/medications/schedules/my",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_record_adherence(async_client):
    token, _ = await _register(async_client, "med3@example.com")
    sched_resp = await async_client.post(
        "/api/medications/schedules",
        json={"medication_name": "Metformin"},
        headers={"Authorization": f"Bearer {token}"},
    )
    schedule_id = sched_resp.json()["id"]
    resp = await async_client.post(
        "/api/medications/adherence",
        json={"schedule_id": schedule_id, "was_taken": True},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 201
    assert resp.json()["was_taken"] is True


@pytest.mark.asyncio
async def test_non_patient_cannot_see_schedules(async_client):
    token, _ = await _register(async_client, "medstaff@example.com", "hospital_staff")
    resp = await async_client.get(
        "/api/medications/schedules/my",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 403
