"""Extended tests covering prescription service paths not hit by the basic suite."""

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
    resp = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    return resp.json()["organization_id"]


@pytest.mark.asyncio
async def test_verify_prescription(async_client):
    """Covers prescription_service.verify_prescription (doctor owns the prescription)."""
    doctor_token, _ = await _register(async_client, "rxvdoc@example.com", "doctor")
    hospital_id = await _get_hospital_id(async_client, doctor_token)

    patient_token, patient_id = await _register(async_client, "rxvpt@example.com", "patient")
    # Establish care relationship
    await async_client.post(
        "/api/appointments",
        json={"hospital_id": hospital_id, "reason": "Care link"},
        headers={"Authorization": f"Bearer {patient_token}"},
    )

    create_resp = await async_client.post(
        "/api/prescriptions",
        data={"patient_id": patient_id, "ocr_text": "Paracetamol 500mg"},
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert create_resp.status_code == 201
    rx_id = create_resp.json()["id"]

    resp = await async_client.put(
        f"/api/prescriptions/{rx_id}/verify",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["is_verified"] is True


@pytest.mark.asyncio
async def test_list_prescriptions_for_patient(async_client):
    """Covers prescription_service.list_by_patient (doctor with care relationship)."""
    doctor_token, _ = await _register(async_client, "rxlistdoc@example.com", "doctor")
    hospital_id = await _get_hospital_id(async_client, doctor_token)

    patient_token, patient_id = await _register(async_client, "rxlistpt@example.com", "patient")
    await async_client.post(
        "/api/appointments",
        json={"hospital_id": hospital_id, "reason": "Care link"},
        headers={"Authorization": f"Bearer {patient_token}"},
    )

    await async_client.post(
        "/api/prescriptions",
        data={"patient_id": patient_id, "ocr_text": "Ibuprofen 400mg"},
        headers={"Authorization": f"Bearer {doctor_token}"},
    )

    resp = await async_client.get(
        f"/api/prescriptions/patient/{patient_id}",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200
    items = resp.json()
    assert isinstance(items, list)
    assert len(items) >= 1


@pytest.mark.asyncio
async def test_get_prescription_ocr(async_client):
    """Covers the OCRResultOut endpoint on the prescriptions router."""
    doctor_token, _ = await _register(async_client, "rxocrdoc@example.com", "doctor")
    hospital_id = await _get_hospital_id(async_client, doctor_token)

    patient_token, patient_id = await _register(async_client, "rxocrpt@example.com", "patient")
    await async_client.post(
        "/api/appointments",
        json={"hospital_id": hospital_id, "reason": "OCR test"},
        headers={"Authorization": f"Bearer {patient_token}"},
    )

    corrected_fields_json = '{"uncertain_fields": [{"key": "dosage", "value": "500mg", "confidence": 42.0}]}'
    create_resp = await async_client.post(
        "/api/prescriptions",
        data={
            "patient_id": patient_id,
            "ocr_text": "Amoxicillin 500mg twice daily",
            "corrected_fields": corrected_fields_json,
        },
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert create_resp.status_code == 201
    rx_id = create_resp.json()["id"]

    resp = await async_client.get(
        f"/api/prescriptions/{rx_id}/ocr",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["raw_text"] == "Amoxicillin 500mg twice daily"
    assert body["confidence_score"] == 0.0
    assert isinstance(body["uncertain_fields"], list)
    assert len(body["uncertain_fields"]) == 1
    field = body["uncertain_fields"][0]
    assert field["key"] == "dosage"
    assert field["value"] == "500mg"
    assert field["confidence"] == 42.0


@pytest.mark.asyncio
async def test_get_prescription_not_found(async_client):
    """Covers 404 path in prescription_service.get_by_id."""
    doctor_token, _ = await _register(async_client, "rxnfdoc@example.com", "doctor")
    resp = await async_client.get(
        "/api/prescriptions/00000000-0000-0000-0000-999999999994",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_verify_prescription_not_found(async_client):
    """Covers 404 path in prescription_service.verify_prescription."""
    doctor_token, _ = await _register(async_client, "rxvnfdoc@example.com", "doctor")
    resp = await async_client.put(
        "/api/prescriptions/00000000-0000-0000-0000-999999999993/verify",
        headers={"Authorization": f"Bearer {doctor_token}"},
    )
    assert resp.status_code == 404
