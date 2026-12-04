"""Tests for security utilities: hashing, JWT, RBAC."""

import pytest
from datetime import timedelta

from app.security.hashing import hash_password, verify_password
from app.security.jwt import create_access_token, decode_token
from fastapi import HTTPException


class TestHashing:
    def test_hash_produces_different_values_each_call(self):
        h1 = hash_password("secret")
        h2 = hash_password("secret")
        # bcrypt uses a random salt each call
        assert h1 != h2

    def test_verify_correct_password(self):
        hashed = hash_password("correct")
        assert verify_password("correct", hashed) is True

    def test_verify_wrong_password(self):
        hashed = hash_password("correct")
        assert verify_password("wrong", hashed) is False


class TestJWT:
    def test_round_trip(self):
        token = create_access_token({"sub": "user-123", "role": "patient"})
        payload = decode_token(token)
        assert payload["sub"] == "user-123"
        assert payload["role"] == "patient"

    def test_expired_token_raises_401(self):
        token = create_access_token(
            {"sub": "user-123", "role": "patient"},
            expires_delta=timedelta(seconds=-1),
        )
        with pytest.raises(HTTPException) as exc_info:
            decode_token(token)
        assert exc_info.value.status_code == 401

    def test_invalid_token_raises_401(self):
        with pytest.raises(HTTPException) as exc_info:
            decode_token("not.a.real.token")
        assert exc_info.value.status_code == 401


class TestRBAC:
    @pytest.mark.asyncio
    async def test_wrong_role_raises_403(self, async_client):
        # Register a hospital_staff user, then try to access patient-only route
        reg = await async_client.post(
            "/api/auth/register",
            json={
                "email": "rbac_staff@example.com",
                "password": "pass1234",
                "role": "hospital_staff",
                "organization_name": "Org rbac_staff@example.com",
                "registration_number": "REG-rbac_staff@example.com",
            },
        )
        assert reg.status_code == 201
        token = reg.json()["access_token"]
        resp = await async_client.get(
            "/api/patients/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert resp.status_code == 403

    @pytest.mark.asyncio
    async def test_no_token_raises_401(self, async_client):
        resp = await async_client.get("/api/patients/me")
        assert resp.status_code == 401

