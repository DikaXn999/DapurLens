from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.database import get_db
from app.main import app
from app.models import Food


class FakeQuery:
    def __init__(self, foods):
        self.foods = list(foods)

    def filter(self, *conditions):
        for condition in conditions:
            key = condition.left.key
            value = condition.right.value
            self.foods = [
                food for food in self.foods
                if getattr(food, key) == value
            ]
        return self

    def first(self):
        return self.foods[0] if self.foods else None


class FakeDB:
    def __init__(self, foods):
        self.foods = foods
        self.commit_count = 0

    def query(self, model):
        assert model is Food
        return FakeQuery(self.foods)

    def commit(self):
        self.commit_count += 1

    def refresh(self, food):
        pass


def make_food():
    return SimpleNamespace(
        id=1,
        slug="nasi-goreng",
        name="Nasi Goreng",
        region="Indonesia",
        tags=["daerah"],
        emoji="??",
        description="Resep uji",
        gradient_from="#ffffff",
        gradient_to="#eeeeee",
        ingredients=["Nasi"],
        steps=["Goreng"],
        ingredient_items=None,
        recipe_steps=None,
        owner_id=1,
        view_count=0,
    )


def call_detail(db, slug="nasi-goreng"):
    original = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = lambda: db
    try:
        with TestClient(app) as client:
            return client.get(f"/api/foods/{slug}")
    finally:
        app.dependency_overrides = original


def test_opening_recipe_detail_increments_view_count():
    food = make_food()
    db = FakeDB([food])

    first_response = call_detail(db)
    assert first_response.status_code == 200
    assert first_response.json()["viewCount"] == 1

    second_response = call_detail(db)
    assert second_response.status_code == 200
    assert second_response.json()["viewCount"] == 2

    assert food.view_count == 2
    assert db.commit_count == 2


def test_missing_recipe_returns_404_without_increment():
    food = make_food()
    db = FakeDB([food])

    response = call_detail(db, slug="resep-tidak-ada")

    assert response.status_code == 404
    assert food.view_count == 0
    assert db.commit_count == 0
