"""
Unit tests for Authentication API endpoints.
"""

import uuid
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.db.database import init_db


@pytest.mark.anyio
async def test_auth_register_and_login():
    await init_db()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as ac:
        unique_email = f"sarah.{uuid.uuid4().hex[:6]}@bridge-tech.org"
        # 1. Register a new user
        reg_payload = {
            "name": "Dr. Sarah Connor",
            "email": unique_email,
            "password": "SecureEngineering123!",
        }
        res = await ac.post("/api/auth/register", json=reg_payload)
        assert res.status_code == 201
        data = res.json()
        assert "token" in data
        assert data["user"]["email"] == unique_email

        # 2. Duplicate registration attempt should fail
        res_dup = await ac.post("/api/auth/register", json=reg_payload)
        assert res_dup.status_code == 400

        # 3. Login with correct credentials
        login_payload = {
            "email": unique_email,
            "password": "SecureEngineering123!",
        }
        res_login = await ac.post("/api/auth/login", json=login_payload)
        assert res_login.status_code == 200
        login_data = res_login.json()
        assert login_data["user"]["name"] == "Dr. Sarah Connor"

        # 4. Login with wrong password should fail
        res_wrong = await ac.post(
            "/api/auth/login",
            json={"email": unique_email, "password": "WrongPassword"},
        )
        assert res_wrong.status_code == 401

        # 5. List users
        res_users = await ac.get("/api/auth/users")
        assert res_users.status_code == 200
        users_list = res_users.json()
        assert any(u["email"] == unique_email for u in users_list)
