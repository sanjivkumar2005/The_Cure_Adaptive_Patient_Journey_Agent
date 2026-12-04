"""Extended tests covering patient service paths not hit by the basic suite."""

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
async def test_list_patients_as_doctor(async_client):
    """Covers patient_service.list_patients (no search term)."""
    # Seed a patient first
    await _register(async_client, "listpt1@example.com", "patient")

    doctor_token, _ = await _register(async_client, "drlist@example.com", "doctor")
    resp = await async_client.get(
        "/api/patients",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_list_patients_with_search(async_client):
    """Covers patient_service.list_patients with search parameter."""
    patient_token, _ = await _register(async_client, "searchpt@example.com", "patient")
    # Set a known name so we can search for it
    await async_client.put(
        "/api/patients/me",
        json={"full_name": "SearchablePatient"},
        headers={"Authorization": f"Bearer {patient_token}"},
    )

    doctor_token, _ = await _register(async_client, "drsearch@example.com", "doctor")
    resp = await async_client.get(
        "/api/patients?search=Searchable",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200
    results = resp.json()
    assert any("Searchable" in (p.get("full_name") or "") for p in results)


@pytest.mark.asyncio
async def test_get_full_profile(async_client):
    """Covers patient_service.get_full_profile composite view."""
    patient_token, patient_id = await _register(async_client, "fullprofile@example.com", "patient")
    doctor_token, _ = await _register(async_client, "drfullprofile@example.com", "doctor")

    resp = await async_client.get(
        f"/api/patients/{patient_id}/full-profile",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "profile" in body
    assert "active_insurance" in body
    assert "journey" in body


@pytest.mark.asyncio
async def test_get_full_profile_alias(async_client):
    """Covers /full alias endpoint."""
    patient_token, patient_id = await _register(async_client, "fullalias@example.com", "patient")
    doctor_token, _ = await _register(async_client, "drfullalias@example.com", "doctor")

    resp = await async_client.get(
        f"/api/patients/{patient_id}/full",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_get_patient_by_id_as_doctor(async_client):
    """Covers patient router GET /{patient_id} endpoint."""
    patient_token, patient_id = await _register(async_client, "getbyid@example.com", "patient")
    doctor_token, _ = await _register(async_client, "drgetbyid@example.com", "doctor")

    resp = await async_client.get(
        f"/api/patients/{patient_id}",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_get_patient_by_id_not_found(async_client):
    """Covers 404 path in patient_service.get_profile when user has no profile."""
    doctor_token, _ = await _register(async_client, "drgetnotfound@example.com", "doctor")
    resp = await async_client.get(
        "/api/patients/00000000-0000-0000-0000-999999999995",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 404
