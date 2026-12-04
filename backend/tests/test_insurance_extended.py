"""Extended tests for insurance service and router paths."""

import pytest
from sqlalchemy import insert
from app.models.insurance import InsuranceCompany, InsuranceStaff


async def _register(client, email, role="patient"):
    payload = {"email": email, "password": "pass1234", "role": role}
    if role in ("hospital_staff", "insurance_staff", "doctor"):
        payload["organization_name"] = f"Org {email}"
        payload["registration_number"] = f"REG-{email}"
    resp = await client.post("/api/auth/register", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    return data["access_token"], data["user_id"]


async def _create_company(db_session) -> str:
    import uuid
    company_id = str(uuid.uuid4())
    await db_session.execute(
        insert(InsuranceCompany).values(
            id=company_id,
            name=f"Insurer {company_id[:8]}",
            registration_number=f"REG-{company_id[:8]}",
        )
    )
    await db_session.commit()
    return company_id


async def _link_staff_to_company(db_session, user_id: str, company_id: str) -> None:
    """Update the existing InsuranceStaff row (created by auth registration) to link it to a company."""
    from sqlalchemy import update as sa_update
    from app.models.insurance import InsuranceStaff
    await db_session.execute(
        sa_update(InsuranceStaff)
        .where(InsuranceStaff.user_id == user_id)
        .values(company_id=company_id)
    )
    await db_session.commit()


@pytest.mark.asyncio
async def test_get_claim_by_id(async_client, db_session):
    """Covers insurance_service.get_claim_by_id."""
    patient_token, _ = await _register(async_client, "claimget@example.com")
    company_id = await _create_company(db_session)

    create_resp = await async_client.post(
        "/api/insurance/claims",
        json={"company_id": company_id, "amount_claimed": 300.0},
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    claim_id = create_resp.json()["id"]

    resp = await async_client.get(
        f"/api/insurance/claims/{claim_id}",
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["id"] == claim_id


@pytest.mark.asyncio
async def test_get_claim_not_found(async_client):
    """Covers 404 path in insurance_service.get_claim_by_id."""
    patient_token, _ = await _register(async_client, "claimnf@example.com")
    resp = await async_client.get(
        "/api/insurance/claims/00000000-0000-0000-0000-999999999996",
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_update_claim_status_approved(async_client, db_session):
    """Covers insurance_service.update_claim_status with approved path."""
    patient_token, _ = await _register(async_client, "claimapprove@example.com")
    company_id = await _create_company(db_session)

    create_resp = await async_client.post(
        "/api/insurance/claims",
        json={"company_id": company_id, "amount_claimed": 1000.0},
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    claim_id = create_resp.json()["id"]

    staff_token, staff_id = await _register(async_client, "insstaff_upd@example.com", "insurance_staff")
    await _link_staff_to_company(db_session, staff_id, company_id)

    resp = await async_client.put(
        f"/api/insurance/claims/{claim_id}/status",
        json={"status": "approved", "amount_approved": 800.0},
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "approved"
    assert body["amount_approved"] == 800.0


@pytest.mark.asyncio
async def test_update_claim_status_rejected(async_client, db_session):
    """Covers rejected path which sets resolved_at."""
    patient_token, _ = await _register(async_client, "claimreject@example.com")
    company_id = await _create_company(db_session)

    create_resp = await async_client.post(
        "/api/insurance/claims",
        json={"company_id": company_id, "amount_claimed": 500.0},
        headers={"Authorization": f"Bearer {patient_token}"},
    )
    claim_id = create_resp.json()["id"]

    staff_token, staff_id = await _register(async_client, "insstaff_rej@example.com", "insurance_staff")
    await _link_staff_to_company(db_session, staff_id, company_id)

    resp = await async_client.put(
        f"/api/insurance/claims/{claim_id}/status",
        json={"status": "rejected"},
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "rejected"


@pytest.mark.asyncio
async def test_insurance_dashboard_stats(async_client, db_session):
    """Covers insurance_service dashboard stats endpoint."""
    company_id = await _create_company(db_session)
    staff_token, staff_id = await _register(async_client, "insdash@example.com", "insurance_staff")
    await _link_staff_to_company(db_session, staff_id, company_id)

    resp = await async_client.get(
        "/api/insurance/dashboard/stats",
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert "total_claims" in body
    assert "pending_review" in body


@pytest.mark.asyncio
async def test_insurance_claim_distribution(async_client, db_session):
    """Covers claim distribution endpoint."""
    company_id = await _create_company(db_session)
    staff_token, staff_id = await _register(async_client, "inscldist@example.com", "insurance_staff")
    await _link_staff_to_company(db_session, staff_id, company_id)

    resp = await async_client.get(
        "/api/insurance/dashboard/claim-distribution",
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_list_all_claims_as_staff(async_client, db_session):
    """Covers insurance router list_all_claims endpoint."""
    company_id = await _create_company(db_session)
    staff_token, staff_id = await _register(async_client, "inslistall@example.com", "insurance_staff")
    await _link_staff_to_company(db_session, staff_id, company_id)

    resp = await async_client.get(
        "/api/insurance/claims",
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_list_all_policies_as_staff(async_client, db_session):
    """Covers insurance router list_all_policies endpoint."""
    company_id = await _create_company(db_session)
    staff_token, staff_id = await _register(async_client, "inspolicies@example.com", "insurance_staff")
    await _link_staff_to_company(db_session, staff_id, company_id)

    resp = await async_client.get(
        "/api/insurance/policies",
        headers={"Authorization": f"Bearer {staff_token}"},
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
