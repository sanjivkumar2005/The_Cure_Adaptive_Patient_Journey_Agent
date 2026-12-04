"""Extended tests for appointment service paths not covered by the basic suite."""

import pytest
from datetime import datetime, timezone


async def _register(client, email, role="patient"):
    payload = {"email": email, "password": "pass1234", "role": role}
    if role in ("hospital_staff", "insurance_staff", "doctor"):
        payload["organization_name"] = f"Org {email}"
        payload["registration_number"] = f"REG-{email}"
    resp = await client.post("/api/auth/register", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    return data["access_token"], data["user_id"]


async def _get_hospital_id(client, token: str) -> str:
    resp = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    return resp.json()["organization_id"]


@pytest.mark.asyncio
async def test_doctor_my_appointments(async_client):
    """Covers list_for_doctor branch in /my endpoint."""
    doctor_token, _ = await _register(async_client, "drmy1@example.com", "doctor")
    resp = await async_client.get(
        "/api/appointments/my",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_hospital_staff_my_appointments_returns_empty(async_client):
    """Covers the else branch (non-patient, non-doctor) in /my endpoint."""
    staff_token, _ = await _register(async_client, "staffmy@example.com", "hospital_staff")
    resp = await async_client.get(
        "/api/appointments/my",
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_get_appointment_by_id_as_doctor(async_client):
    """Covers appointment_service.get_by_id when the doctor is at the same hospital."""
    # Create a doctor and get their hospital
    doctor_token, doctor_id = await _register(async_client, "drgetter@example.com", "doctor")
    hospital_id = await _get_hospital_id(async_client, doctor_token)

    # Patient books at that hospital
    patient_token, _ = await _register(async_client, "apptget@example.com", "patient")
    create_resp = await async_client.post(
        "/api/appointments",
        json={"reason": "Checkup for ID test", "hospital_id": hospital_id},
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    assert create_resp.status_code == 201
    appt_id = create_resp.json()["id"]

    resp = await async_client.get(
        f"/api/appointments/{appt_id}",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["id"] == appt_id


@pytest.mark.asyncio
async def test_get_appointment_not_found(async_client):
    """Covers 404 path in appointment_service.get_by_id."""
    doctor_token, _ = await _register(async_client, "drnotfound@example.com", "doctor")
    resp = await async_client.get(
        "/api/appointments/00000000-0000-0000-0000-999999999999",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_appointment_status(async_client):
    """Covers appointment_service.update_status."""
    doctor_token, doctor_id = await _register(async_client, "drupdate@example.com", "doctor")
    hospital_id = await _get_hospital_id(async_client, doctor_token)

    patient_token, _ = await _register(async_client, "apptupd@example.com", "patient")
    create_resp = await async_client.post(
        "/api/appointments",
        json={"reason": "To be confirmed", "hospital_id": hospital_id},
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    appt_id = create_resp.json()["id"]

    resp = await async_client.put(
        f"/api/appointments/{appt_id}/status",
        json={"status": "confirmed", "notes": "Patient confirmed"},
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "confirmed"


@pytest.mark.asyncio
async def test_update_appointment_status_not_found(async_client):
    """Covers 404 path in appointment_service.update_status."""
    doctor_token, _ = await _register(async_client, "drnf2@example.com", "doctor")
    resp = await async_client.put(
        "/api/appointments/00000000-0000-0000-0000-999999999998/status",
        json={"status": "confirmed"},
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_cancel_other_patients_appointment_forbidden(async_client):
    """Covers 403 path in appointment_service.cancel."""
    patient1_token, _ = await _register(async_client, "canceller1@example.com", "patient")
    patient2_token, _ = await _register(async_client, "canceller2@example.com", "patient")

    create_resp = await async_client.post(
        "/api/appointments",
        json={"reason": "Patient1 appointment"},
        headers={"Authorization": f"Bearer {patient1_token}"},
    )
    appt_id = create_resp.json()["id"]

    resp = await async_client.delete(
        f"/api/appointments/{appt_id}",
        headers={"Authorization": f"Bearer {patient2_token}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_cancel_appointment_not_found(async_client):
    """Covers 404 path in appointment_service.cancel."""
    patient_token, _ = await _register(async_client, "cancelnf@example.com", "patient")
    resp = await async_client.delete(
        "/api/appointments/00000000-0000-0000-0000-999999999997",
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_list_all_appointments_with_filters(async_client):
    """Covers list_for_hospital with status/sort filters for hospital staff."""
    staff_token, _ = await _register(async_client, "stafffilter@example.com", "hospital_staff")
    hospital_id = await _get_hospital_id(async_client, staff_token)

    patient_token, _ = await _register(async_client, "apptfilter@example.com", "patient")
    await async_client.post(
        "/api/appointments",
        json={"reason": "Filter test", "hospital_id": hospital_id},
        headers={"Authorization": f"Bearer {patient_token}"},
    )

    resp = await async_client.get(
        "/api/appointments?status=pending&sort=desc",
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
