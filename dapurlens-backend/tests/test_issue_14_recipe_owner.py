from fastapi.testclient import TestClient

from app.auth import get_current_user
from app.database import get_db
from app.main import app
from app.models import Food, User
from app.modules.recipes.service import can_modify_food


class FakeQuery:
    def __init__(self, foods):
        self.foods = foods
        self.conditions = []

    def filter(self, *conditions):
        self.conditions.extend(conditions)
        return self

    def first(self):
        for item in self.foods:
            if all(getattr(item, c.left.key) == c.right.value for c in self.conditions):
                return item
        return None


class FakeDB:
    def __init__(self):
        self.foods = []

    def query(self, model):
        if model is Food:
            return FakeQuery(self.foods)
        raise AssertionError(f"Model tidak didukung: {model}")

    def add(self, food):
        self.foods.append(food)

    def delete(self, food):
        self.foods.remove(food)

    def commit(self):
        pass

    def refresh(self, food):
        pass


def make_user(user_id, role):
    return User(
        id=user_id,
        email=f"user{user_id}@example.com",
        name=f"User {user_id}",
        hashed_password="fake-hash",
        role=role,
        is_active=True,
    )


def make_food(slug="nasi-goreng", owner_id=None):
    return Food(
        id=1,
        slug=slug,
        name="Nasi Goreng",
        region="Indonesia",
        tags=["daerah"],
        emoji="x",
        description="Resep uji",
        gradient_from="#ffffff",
        gradient_to="#eeeeee",
        ingredients=["Nasi"],
        steps=["Goreng"],
        owner_id=owner_id,
    )


def recipe_payload(name="Nasi Goreng"):
    return {
        "name": name,
        "region": "Indonesia",
        "tags": ["daerah"],
        "emoji": "x",
        "description": "Resep uji",
        "gradientFrom": "#ffffff",
        "gradientTo": "#eeeeee",
        "ingredients": ["Bahan 1"],
        "steps": ["Langkah 1"],
    }


def call(method, url, fake_db, user, **kwargs):
    original = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = lambda: fake_db
    app.dependency_overrides[get_current_user] = lambda: user
    try:
        return getattr(TestClient(app), method)(url, **kwargs)
    finally:
        app.dependency_overrides = original


# --- Logika izin ---

def test_can_modify_food_rules():
    assert can_modify_food(make_user(1, "KREATOR"), make_food(owner_id=1)) is True
    assert can_modify_food(make_user(2, "KREATOR"), make_food(owner_id=1)) is False
    assert can_modify_food(make_user(99, "ADMIN"), make_food(owner_id=1)) is True
    assert can_modify_food(make_user(1, "KREATOR"), make_food(owner_id=None)) is False
    assert can_modify_food(make_user(99, "ADMIN"), make_food(owner_id=None)) is True


# --- POST ---

def test_post_sets_owner_id_from_token():
    fake_db = FakeDB()
    response = call("post", "/api/foods", fake_db, make_user(5, "KREATOR"), json=recipe_payload())

    assert response.status_code == 201
    assert response.json()["ownerId"] == 5
    assert fake_db.foods[0].owner_id == 5


def test_post_ignores_owner_id_from_body():
    fake_db = FakeDB()
    payload = recipe_payload()
    payload["owner_id"] = 999
    payload["ownerId"] = 999

    response = call("post", "/api/foods", fake_db, make_user(5, "KREATOR"), json=payload)

    assert response.status_code == 201
    assert fake_db.foods[0].owner_id == 5


# --- PATCH ---

def test_owner_can_patch_own_recipe():
    fake_db = FakeDB()
    fake_db.foods.append(make_food(owner_id=1))

    response = call("patch", "/api/foods/nasi-goreng", fake_db, make_user(1, "KREATOR"), json={"name": "Baru"})

    assert response.status_code == 200
    assert response.json()["name"] == "Baru"


def test_non_owner_patch_returns_403():
    fake_db = FakeDB()
    fake_db.foods.append(make_food(owner_id=1))

    response = call("patch", "/api/foods/nasi-goreng", fake_db, make_user(2, "KREATOR"), json={"name": "Hack"})

    assert response.status_code == 403
    assert fake_db.foods[0].name == "Nasi Goreng"


def test_admin_can_patch_any_recipe():
    fake_db = FakeDB()
    fake_db.foods.append(make_food(owner_id=1))

    response = call("patch", "/api/foods/nasi-goreng", fake_db, make_user(99, "ADMIN"), json={"name": "Admin Edit"})

    assert response.status_code == 200


def test_seed_recipe_patch_only_admin():
    fake_db = FakeDB()
    fake_db.foods.append(make_food(owner_id=None))

    forbidden = call("patch", "/api/foods/nasi-goreng", fake_db, make_user(1, "KREATOR"), json={"name": "X"})
    allowed = call("patch", "/api/foods/nasi-goreng", fake_db, make_user(99, "ADMIN"), json={"name": "X"})

    assert forbidden.status_code == 403
    assert allowed.status_code == 200


# --- DELETE ---

def test_owner_can_delete_own_recipe():
    fake_db = FakeDB()
    fake_db.foods.append(make_food(owner_id=1))

    response = call("delete", "/api/foods/nasi-goreng", fake_db, make_user(1, "KREATOR"))

    assert response.status_code == 204
    assert fake_db.foods == []


def test_non_owner_delete_returns_403():
    fake_db = FakeDB()
    fake_db.foods.append(make_food(owner_id=1))

    response = call("delete", "/api/foods/nasi-goreng", fake_db, make_user(2, "KREATOR"))

    assert response.status_code == 403
    assert len(fake_db.foods) == 1


def test_admin_can_delete_any_recipe():
    fake_db = FakeDB()
    fake_db.foods.append(make_food(owner_id=1))

    response = call("delete", "/api/foods/nasi-goreng", fake_db, make_user(99, "ADMIN"))

    assert response.status_code == 204
    assert fake_db.foods == []


def test_seed_recipe_delete_only_admin():
    fake_db = FakeDB()
    fake_db.foods.append(make_food(owner_id=None))

    forbidden = call("delete", "/api/foods/nasi-goreng", fake_db, make_user(1, "KREATOR"))
    assert forbidden.status_code == 403
    assert len(fake_db.foods) == 1

    allowed = call("delete", "/api/foods/nasi-goreng", fake_db, make_user(99, "ADMIN"))
    assert allowed.status_code == 204
    assert fake_db.foods == []


def test_patch_nonexistent_recipe_returns_404():
    response = call("patch", "/api/foods/tidak-ada", FakeDB(), make_user(1, "KREATOR"), json={"name": "X"})
    assert response.status_code == 404