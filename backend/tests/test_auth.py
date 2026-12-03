"""Integration tests for /api/auth routes."""

import pytest


@pytest.mark.asyncio
async def test_register_patient_returns_token(async_client):
    resp = await async_client.post(
        "/api/auth/register",
        json={"email": "patient@example.com", "password": "pass1234", "role": "patient"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert "access_token" in body
    assert body["role"] == "patient"
    assert "user_id" in body


@pytest.mark.asyncio
async def test_register_duplicate_email_returns_409(async_client):
    payload = {"email": "dup@example.com", "password": "pass1234", "role": "patient"}
    await async_client.post("/api/auth/register", json=payload)
    resp = await async_client.post("/api/auth/register", json=payload)
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_login_valid_credentials(async_client):
    await async_client.post(
        "/api/auth/register",
        json={"email": "logintest@example.com", "password": "mypassword", "role": "patient"},
    )
    resp = await async_client.post(
        "/api/auth/login",
        json={"email": "logintest@example.com", "password": "mypassword"},
    )
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_login_wrong_password_returns_401(async_client):
    await async_client.post(
        "/api/auth/register",
        json={"email": "wrongpw@example.com", "password": "correct", "role": "patient"},
    )
    resp = await async_client.post(
        "/api/auth/login",
        json={"email": "wrongpw@example.com", "password": "incorrect"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_me_returns_user_info(async_client):
    reg = await async_client.post(
        "/api/auth/register",
        json={"email": "me@example.com", "password": "pass5678", "role": "patient"},
    )
    token = reg.json()["access_token"]
    resp = await async_client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 200
    assert resp.json()["email"] == "me@example.com"


@pytest.mark.asyncio
async def test_me_without_token_returns_401(async_client):
    resp = await async_client.get("/api/auth/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_register_invalid_role_returns_400(async_client):
    resp = await async_client.post(
        "/api/auth/register",
        json={"email": "badrole@example.com", "password": "pass", "role": "superuser"},
    )
    assert resp.status_code == 400
