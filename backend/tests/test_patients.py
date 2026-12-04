"""Integration tests for /api/patients routes."""

import pytest


async def _register_patient(client, email="pt@example.com", password="pass1234"):
    resp = await client.post(
        "/api/auth/register",
        json={"email": email, "password": password, "role": "patient"},
    )
    assert resp.status_code == 201
    return resp.json()["access_token"]


@pytest.mark.asyncio
async def test_get_my_profile_created_on_register(async_client):
    token = await _register_patient(async_client, "pt1@example.com")
    resp = await async_client.get(
        "/api/patients/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_update_my_profile(async_client):
    token = await _register_patient(async_client, "pt2@example.com")
    resp = await async_client.put(
        "/api/patients/me",
        json={"full_name": "Alice Smith", "blood_type": "O+"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["full_name"] == "Alice Smith"
    assert body["blood_type"] == "O+"


@pytest.mark.asyncio
async def test_non_patient_cannot_access_patient_me(async_client):
    # Register as hospital_staff
    reg = await async_client.post(
        "/api/auth/register",
        json={
            "email": "staff@example.com",
            "password": "pass",
            "role": "hospital_staff",
            "organization_name": "Org staff@example.com",
            "registration_number": "REG-staff@example.com",
        },
    )
    token = reg.json()["access_token"]
    resp = await async_client.get(
        "/api/patients/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 403
