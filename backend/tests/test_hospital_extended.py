"""Tests covering hospital dashboard endpoints."""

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
async def test_hospital_dashboard_stats(async_client):
    """Covers hospital router dashboard/stats."""
    staff_token, _ = await _register(async_client, "hospstats@example.com", "hospital_staff")
    resp = await async_client.get(
        "/api/hospital/dashboard/stats",
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "today_appointments" in body
    assert "active_patients" in body
    assert "pending_prescriptions" in body
    assert "doctors_available" in body


@pytest.mark.asyncio
async def test_hospital_weekly_appointments(async_client):
    """Covers hospital router dashboard/weekly-appointments."""
    staff_token, _ = await _register(async_client, "hospweekly@example.com", "hospital_staff")
    resp = await async_client.get(
        "/api/hospital/dashboard/weekly-appointments",
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert resp.status_code == 200
    items = resp.json()
    assert isinstance(items, list)
    assert len(items) == 7  # one entry per day of the week


@pytest.mark.asyncio
async def test_hospital_list_doctors(async_client):
    """Covers hospital router /doctors list."""
    staff_token, _ = await _register(async_client, "hospdoctors@example.com", "hospital_staff")
    resp = await async_client.get(
        "/api/hospital/doctors",
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_patient_cannot_access_hospital_dashboard(async_client):
    """Covers RBAC rejection on hospital dashboard."""
    patient_token, _ = await _register(async_client, "hospptrbac@example.com", "patient")
    resp = await async_client.get(
        "/api/hospital/dashboard/stats",
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    assert resp.status_code == 403
