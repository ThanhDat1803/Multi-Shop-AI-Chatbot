from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models import Admin


def test_login_success_and_me(client: TestClient, admin_user: Admin) -> None:
    resp = client.post(
        "/api/auth/login",
        json={"username": admin_user.username, "password": "Admin@12345"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]
    assert data["expires_in"] > 0
    assert data["admin"]["username"] == admin_user.username
    assert "password_hash" not in data["admin"]

    me_resp = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["username"] == admin_user.username


def test_login_wrong_password(client: TestClient, admin_user: Admin) -> None:
    resp = client.post(
        "/api/auth/login",
        json={"username": admin_user.username, "password": "wrong-password"},
    )
    assert resp.status_code == 401
    body = resp.json()
    assert body["error"]["code"] == "UNAUTHORIZED"
    assert "không chính xác" in body["error"]["message"]


def test_login_inactive_admin(client: TestClient, db_session: Session) -> None:
    inactive = Admin(
        username="locked_admin",
        password_hash=hash_password("Secret@123"),
        full_name="Locked",
        is_active=False,
    )
    db_session.add(inactive)
    db_session.commit()

    resp = client.post(
        "/api/auth/login",
        json={"username": "locked_admin", "password": "Secret@123"},
    )
    assert resp.status_code == 401
    assert "khóa" in resp.json()["error"]["message"]


def test_me_requires_valid_token(client: TestClient, admin_user: Admin) -> None:
    no_token = client.get("/api/auth/me")
    assert no_token.status_code == 401
    assert no_token.json()["error"]["code"] == "UNAUTHORIZED"

    bad_token = client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.token"})
    assert bad_token.status_code == 401

    settings = get_settings()
    expired_payload = {
        "sub": str(admin_user.id),
        "iat": int((datetime.now(timezone.utc) - timedelta(hours=2)).timestamp()),
        "exp": int((datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()),
    }
    expired_token = jwt.encode(
        expired_payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    expired_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert expired_resp.status_code == 401
    assert "hết hạn" in expired_resp.json()["error"]["message"]
