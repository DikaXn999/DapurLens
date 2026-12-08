from fastapi.testclient import TestClient

from app.database import get_db
from app.gateway.dependencies import get_current_user
from app.main import app
from app.models import Food, User


class FakeQuery:
    def __init__(self, recipes):
        self.recipes = list(recipes)

    def filter(self, *conditions):
        for condition in conditions:
            key = condition.left.key
            value = condition.right.value
            self.recipes = [
                recipe for recipe in self.recipes
                if getattr(recipe, key) == value
            ]
        return self

    def all(self):
        return self.recipes


class FakeDB:
    def __init__(self, recipes):
        self.recipes = recipes

    def query(self, model):
        assert model is Food
        return FakeQuery(self.recipes)


def make_user(user_id, role="KREATOR"):
    return User(
        id=user_id,
        email=f"user{user_id}@example.com",
        name=f"User {user_id}",
        hashed_password="fake-hash",
        role=role,
        is_active=True,
    )


def make_recipe(recipe_id, owner_id, view_count):
    return Food(
        id=recipe_id,
        slug=f"resep-{recipe_id}",
        name=f"Resep {recipe_id}",
        region="Indonesia",
        tags=["daerah"],
        emoji="x",
        description="Resep uji",
        gradient_from="#ffffff",
        gradient_to="#eeeeee",
        owner_id=owner_id,
        view_count=view_count,
    )


def call_stats(db, user):
    original = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: user
    try:
        with TestClient(app) as client:
            return client.get("/api/creators/me/stats")
    finally:
        app.dependency_overrides = original


def test_creator_gets_stats_for_own_recipes_only():
    creator = make_user(1)
    db = FakeDB([
        make_recipe(1, owner_id=1, view_count=10),
        make_recipe(2, owner_id=1, view_count=25),
        make_recipe(3, owner_id=2, view_count=100),
        make_recipe(4, owner_id=None, view_count=50),
    ])

    response = call_stats(db, creator)

    assert response.status_code == 200
    assert response.json() == {
        "total_recipes": 2,
        "total_views": 35,
    }


def test_creator_with_no_recipes_gets_zero_stats():
    response = call_stats(FakeDB([]), make_user(1))

    assert response.status_code == 200
    assert response.json() == {
        "total_recipes": 0,
        "total_views": 0,
    }


def test_regular_user_cannot_access_creator_stats():
    response = call_stats(FakeDB([]), make_user(1, role="PENGGUNA"))

    assert response.status_code == 403


def test_admin_cannot_access_creator_stats():
    response = call_stats(FakeDB([]), make_user(1, role="ADMIN"))

    assert response.status_code == 403
