"""Integration tests for /api/notifications routes."""

import pytest
from sqlalchemy import insert
from app.models.notification import Notification


async def _register(client, email, role="patient"):
    resp = await client.post(
        "/api/auth/register",
        json={"email": email, "password": "pass1234", "role": role},
    )
    assert resp.status_code == 201
    return resp.json()["access_token"], resp.json()["user_id"]


async def _seed_notification(db_session, user_id: str):
    import uuid
    notif_id = str(uuid.uuid4())
    await db_session.execute(
        insert(Notification).values(
            id=notif_id,
            user_id=user_id,
            title="Test Notification",
            message="Hello from tests",
            is_read=False,
        )
    )
    await db_session.commit()
    return notif_id


@pytest.mark.asyncio
async def test_list_notifications_empty(async_client):
    token, _ = await _register(async_client, "notif1@example.com")
    resp = await async_client.get(
        "/api/notifications",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


@pytest.mark.asyncio
async def test_list_notifications_with_data(async_client, db_session):
    token, user_id = await _register(async_client, "notif2@example.com")
    await _seed_notification(db_session, user_id)
    resp = await async_client.get(
        "/api/notifications",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


@pytest.mark.asyncio
async def test_mark_all_read(async_client, db_session):
    token, user_id = await _register(async_client, "notif3@example.com")
    await _seed_notification(db_session, user_id)
    resp = await async_client.put(
        "/api/notifications/read-all",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_unauthenticated_returns_401(async_client):
    resp = await async_client.get("/api/notifications")
    assert resp.status_code == 401
