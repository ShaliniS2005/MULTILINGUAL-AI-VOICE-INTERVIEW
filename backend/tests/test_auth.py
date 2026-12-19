"""Tests for Authentication & MongoDB user operations."""

import os
import uuid
import pytest
from fastapi.testclient import TestClient

os.environ["MONGODB_DB_NAME"] = f"test_interview_{uuid.uuid4().hex[:8]}"

from app.main import app  # noqa: E402
from app.database import get_database, get_mongo_client, ensure_indexes  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def test_db_lifecycle():
    ensure_indexes()
    yield
    db_name = os.environ["MONGODB_DB_NAME"]
    get_mongo_client().drop_database(db_name)


client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["database"] == "connected"


def test_register_login_me_and_password_reset():
    # Mismatched passwords
    bad_reg = client.post(
        "/api/auth/register",
        json={
            "name": "Shalini S",
            "email": "shalini@example.com",
            "password": "Password123",
            "confirm_password": "WrongPassword",
        },
    )
    assert bad_reg.status_code == 422

    # Valid registration
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Shalini S",
            "email": "shalini@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    assert reg.status_code == 201
    reg_data = reg.json()
    assert reg_data["access_token"]
    assert reg_data["user"]["email"] == "shalini@example.com"
    assert reg_data["user"]["role"] == "candidate"

    # Duplicate email rejected
    dup = client.post(
        "/api/auth/register",
        json={
            "name": "Shalini S",
            "email": "shalini@example.com",
            "password": "Password123",
            "confirm_password": "Password123",
        },
    )
    assert dup.status_code == 409

    # Unauthorized /me rejected
    unauth = client.get("/api/auth/me")
    assert unauth.status_code == 401

    # Wrong password rejected
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "shalini@example.com", "password": "Incorrect"},
    )
    assert bad_login.status_code == 401

    # Valid login
    login = client.post(
        "/api/auth/login",
        json={"email": "shalini@example.com", "password": "Password123"},
    )
    assert login.status_code == 200
    token = login.json()["access_token"]

    # Authorized /me
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["user"]["name"] == "Shalini S"

    # Forgot & Reset password flow
    forgot = client.post(
        "/api/auth/forgot-password",
        json={"email": "shalini@example.com"},
    )
    assert forgot.status_code == 200
    reset_token = forgot.json()["reset_token"]
    assert reset_token

    reset = client.post(
        "/api/auth/reset-password",
        json={
            "email": "shalini@example.com",
            "reset_token": reset_token,
            "new_password": "NewPassword456",
            "confirm_password": "NewPassword456",
        },
    )
    assert reset.status_code == 200

    # Login with new password works
    new_login = client.post(
        "/api/auth/login",
        json={"email": "shalini@example.com", "password": "NewPassword456"},
    )
    assert new_login.status_code == 200
