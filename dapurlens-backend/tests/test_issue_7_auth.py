import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.models import User
from app.auth import require_role, _user_from_token, get_current_user
from app.database import get_db
from app.main import app
import app.modules.users.service as users_service
import app.auth as auth_module


# Database palsu untuk pengujian tanpa mengubah database PostgreSQL.
class FakeQuery:
    def __init__(self, user):
        self.user = user

    def filter(self, *args):
        return self

    def first(self):
        return self.user


class FakeDB:
    def __init__(self, user):
        self.user = user

    def query(self, *args):
        return FakeQuery(self.user)


def create_fake_user(role="PENGGUNA", is_active=True):
    return User(
        id=1,
        email="test@example.com",
        name="Test User",
        hashed_password="fake-hash",
        role=role,
        is_active=is_active,
    )


def test_login_rejects_suspended_account(monkeypatch):
    """Akun tidak aktif harus ditolak saat login."""
    fake_user = create_fake_user(is_active=False)

    monkeypatch.setattr(users_service, "verify_password", lambda *args: True)
    monkeypatch.setattr(
        users_service,
        "create_access_token",
        lambda **kwargs: "test-token",
    )

    app.dependency_overrides[get_db] = lambda: FakeDB(fake_user)

    try:
        response = TestClient(app).post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "password123",
            },
        )
    finally:
        app.dependency_overrides.pop(get_db, None)

    assert response.status_code == 401
    assert "ditangguhkan" in response.json()["detail"].lower()


def test_suspended_user_token_is_rejected(monkeypatch):
    """Token lama milik akun yang ditangguhkan harus ditolak."""
    fake_user = create_fake_user(is_active=False)

    monkeypatch.setattr(
        auth_module.jwt,
        "decode",
        lambda *args, **kwargs: {"sub": "1"},
    )

    db = FakeDB(fake_user)

    with pytest.raises(HTTPException) as error:
        _user_from_token("fake-token", db)

    assert error.value.status_code == 401


@pytest.mark.parametrize("role", ["KREATOR", "ADMIN"])
def test_require_role_allows_creator_and_admin(role):
    """KREATOR dan ADMIN boleh mengelola makanan."""
    fake_user = create_fake_user(role=role)

    role_dependency = require_role("KREATOR", "ADMIN")
    result = role_dependency(current_user=fake_user)

    assert result == fake_user


def test_require_role_rejects_regular_user():
    """PENGGUNA tidak boleh mengelola makanan."""
    fake_user = create_fake_user(role="PENGGUNA")

    role_dependency = require_role("KREATOR", "ADMIN")

    with pytest.raises(HTTPException) as error:
        role_dependency(current_user=fake_user)

    assert error.value.status_code == 403


def test_missing_token_returns_401():
    """Request tanpa token harus ditolak."""
    response = TestClient(app).get("/api/auth/me")

    assert response.status_code == 401


def test_invalid_token_returns_401():
    """Request dengan token palsu harus ditolak."""
    response = TestClient(app).get(
        "/api/auth/me",
        headers={"Authorization": "Bearer token-palsu"},
    )

    assert response.status_code == 401