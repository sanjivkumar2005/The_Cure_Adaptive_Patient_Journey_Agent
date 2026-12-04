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


async def _get_hospital_id(client, token: str) -> str:
    """Return the caller's organization_id from /api/auth/me."""
    resp = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    return resp.json()["organization_id"]


@pytest.mark.asyncio
async def test_list_patients_as_doctor(async_client):
    """Covers patient_service.list_patients scoped to a hospital via care relationship."""
    # Register doctor (creates a hospital)
    doctor_token, _ = await _register(async_client, "drlist2@example.com", "doctor")
    hospital_id = await _get_hospital_id(async_client, doctor_token)

    # Patient books an appointment at the doctor's hospital
    patient_token, patient_id = await _register(async_client, "listpt1b@example.com", "patient")
    await async_client.post(
        "/api/appointments",
        json={"hospital_id": hospital_id, "reason": "Linked"},
        headers={"Authorization": f"Bearer {patient_token}"},
    )

    resp = await async_client.get(
        "/api/patients",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200
    ids = [p["user_id"] for p in resp.json()]
    assert patient_id in ids


@pytest.mark.asyncio
async def test_list_patients_with_search(async_client):
    """Covers patient_service.list_patients with search parameter (care relationship required)."""
    doctor_token, _ = await _register(async_client, "drsearch2@example.com", "doctor")
    hospital_id = await _get_hospital_id(async_client, doctor_token)

    patient_token, patient_id = await _register(async_client, "searchpt2@example.com", "patient")
    # Set a known name so we can search for it
    await async_client.put(
        "/api/patients/me",
        json={"full_name": "SearchablePatientExt"},
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    # Book appointment to establish care relationship
    await async_client.post(
        "/api/appointments",
        json={"hospital_id": hospital_id, "reason": "Search test"},
        headers={"Authorization": f"Bearer {patient_token}"},
    )

    resp = await async_client.get(
        "/api/patients?search=SearchablePatientExt",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200
    results = resp.json()
    assert any("SearchablePatientExt" in (p.get("full_name") or "") for p in results)


@pytest.mark.asyncio
async def test_get_full_profile(async_client):
    """Covers patient_service.get_full_profile composite view (care relationship required)."""
    doctor_token, _ = await _register(async_client, "drfullprofile2@example.com", "doctor")
    hospital_id = await _get_hospital_id(async_client, doctor_token)

    patient_token, patient_id = await _register(async_client, "fullprofile2@example.com", "patient")
    await async_client.post(
        "/api/appointments",
        json={"hospital_id": hospital_id, "reason": "Full profile test"},
        headers={"Authorization": f"Bearer {patient_token}"},
    )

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
    """Covers /full alias endpoint (care relationship required)."""
    doctor_token, _ = await _register(async_client, "drfullalias2@example.com", "doctor")
    hospital_id = await _get_hospital_id(async_client, doctor_token)

    patient_token, patient_id = await _register(async_client, "fullalias2@example.com", "patient")
    await async_client.post(
        "/api/appointments",
        json={"hospital_id": hospital_id, "reason": "Alias test"},
        headers={"Authorization": f"Bearer {patient_token}"},
    )

    resp = await async_client.get(
        f"/api/patients/{patient_id}/full",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_get_patient_by_id_as_doctor(async_client):
    """Covers patient router GET /{patient_id} endpoint (care relationship required)."""
    doctor_token, _ = await _register(async_client, "drgetbyid2@example.com", "doctor")
    hospital_id = await _get_hospital_id(async_client, doctor_token)

    patient_token, patient_id = await _register(async_client, "getbyid2@example.com", "patient")
    await async_client.post(
        "/api/appointments",
        json={"hospital_id": hospital_id, "reason": "Get by id"},
        headers={"Authorization": f"Bearer {patient_token}"},
    )

    resp = await async_client.get(
        f"/api/patients/{patient_id}",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_get_patient_by_id_no_care_relationship_returns_403(async_client):
    """Staff without a care relationship for the patient gets 403."""
    doctor_token, _ = await _register(async_client, "drgetnotfound2@example.com", "doctor")
    # Register a patient at a different hospital — no appointment with this doctor
    patient_token, patient_id = await _register(async_client, "otherptatient2@example.com", "patient")

    resp = await async_client.get(
        f"/api/patients/{patient_id}",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 403


@pytest.mark.asyncio
async def test_list_patients_no_care_relationship_returns_empty(async_client):
    """A doctor with no patients booked at their hospital gets an empty list."""
    doctor_token, _ = await _register(async_client, "drnopt@example.com", "doctor")
    resp = await async_client.get(
        "/api/patients",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200
    assert resp.json() == []
