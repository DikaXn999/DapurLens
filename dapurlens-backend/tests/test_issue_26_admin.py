from contextlib import contextmanager

from fastapi.testclient import TestClient

from app.auth import get_current_user
from app.database import get_db
from app.main import app
from app.models import User


class FakeQuery:
    def __init__(self, users):
        self.users = list(users)

    def filter(self, *criteria):
        for criterion in criteria:
            value = getattr(criterion.right, "value", None)
            if value is not None:
                self.users = [
                    user for user in self.users
                    if user.id == value
                ]
        return self

    def order_by(self, *args):
        self.users.sort(key=lambda user: user.id)
        return self

    def offset(self, value):
        self.users = self.users[value:]
        return self

    def limit(self, value):
        self.users = self.users[:value]
        return self

    def first(self):
        return self.users[0] if self.users else None

    def all(self):
        return self.users


class FakeDB:
    def __init__(self, users):
        self.users = users

    def query(self, *args):
        return FakeQuery(self.users)

    def commit(self):
        pass

    def refresh(self, user):
        pass


def create_user(user_id, role="PENGGUNA", is_active=True):
    return User(
        id=user_id,
        email=f"user{user_id}@example.com",
        name=f"User {user_id}",
        hashed_password="rahasia-hash",
        role=role,
        is_active=is_active,
    )


@contextmanager
def admin_client(db, current_user):
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: current_user

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(get_current_user, None)


def test_admin_can_list_users_without_password_hash():
    admin = create_user(1, role="ADMIN")
    regular_user = create_user(2)
    db = FakeDB([admin, regular_user])

    with admin_client(db, admin) as client:
        response = client.get("/api/admin/users")

    assert response.status_code == 200
    data = response.json()

    assert len(data) == 2
    assert data[0]["email"] == "user1@example.com"
    assert data[1]["email"] == "user2@example.com"
    assert "hashed_password" not in str(data)
    assert "rahasia-hash" not in str(data)


def test_regular_user_cannot_list_users():
    regular_user = create_user(1)
    db = FakeDB([regular_user])

    with admin_client(db, regular_user) as client:
        response = client.get("/api/admin/users")

    assert response.status_code == 403


def test_admin_can_suspend_user():
    admin = create_user(1, role="ADMIN")
    target = create_user(2)
    db = FakeDB([admin, target])

    with admin_client(db, admin) as client:
        response = client.patch(
            "/api/admin/users/2/status",
            json={"is_active": False},
        )

    assert response.status_code == 200
    assert response.json()["is_active"] is False
    assert target.is_active is False


def test_admin_can_reactivate_user():
    admin = create_user(1, role="ADMIN")
    target = create_user(2, is_active=False)
    db = FakeDB([admin, target])

    with admin_client(db, admin) as client:
        response = client.patch(
            "/api/admin/users/2/status",
            json={"is_active": True},
        )

    assert response.status_code == 200
    assert response.json()["is_active"] is True
    assert target.is_active is True


def test_admin_cannot_suspend_own_account():
    admin = create_user(1, role="ADMIN")
    db = FakeDB([admin])

    with admin_client(db, admin) as client:
        response = client.patch(
            "/api/admin/users/1/status",
            json={"is_active": False},
        )

    assert response.status_code == 400
    assert admin.is_active is True


def test_update_status_returns_404_for_missing_user():
    admin = create_user(1, role="ADMIN")
    db = FakeDB([admin])

    with admin_client(db, admin) as client:
        response = client.patch(
            "/api/admin/users/99/status",
            json={"is_active": False},
        )

    assert response.status_code == 404


def test_admin_list_supports_pagination():
    admin = create_user(1, role="ADMIN")
    users = [admin] + [create_user(i) for i in range(2, 6)]
    db = FakeDB(users)

    with admin_client(db, admin) as client:
        response = client.get("/api/admin/users?limit=2&offset=1")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert data[0]["id"] == 2
    assert data[1]["id"] == 3
