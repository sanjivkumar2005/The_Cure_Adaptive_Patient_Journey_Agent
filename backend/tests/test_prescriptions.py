"""Integration tests for /api/prescriptions routes."""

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
async def test_doctor_can_create_prescription(async_client):
    patient_token, patient_id = await _register(async_client, "rxpt@example.com", "patient")
    doctor_token, doctor_id = await _register(async_client, "rxdoc@example.com", "doctor")
    resp = await async_client.post(
        "/api/prescriptions",
        data={"patient_id": patient_id, "ocr_text": "Aspirin 100mg"},
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["raw_ocr_text"] == "Aspirin 100mg"


@pytest.mark.asyncio
async def test_patient_cannot_create_prescription(async_client):
    patient_token, patient_id = await _register(async_client, "rxpt2@example.com", "patient")
    resp = await async_client.post(
        "/api/prescriptions",
        data={"patient_id": patient_id},
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_get_prescription_by_id(async_client):
    patient_token, patient_id = await _register(async_client, "rxpt3@example.com", "patient")
    doctor_token, _ = await _register(async_client, "rxdoc3@example.com", "doctor")
    create_resp = await async_client.post(
        "/api/prescriptions",
        data={"patient_id": patient_id},
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    rx_id = create_resp.json()["id"]
    resp = await async_client.get(
        f"/api/prescriptions/{rx_id}",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["id"] == rx_id
