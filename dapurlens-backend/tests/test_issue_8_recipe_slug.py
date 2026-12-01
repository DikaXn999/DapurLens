
from fastapi.testclient import TestClient

from app.auth import get_current_user
from app.database import get_db
from app.main import app
from app.models import Food, User

def setup_dependencies(fake_db, authenticated=True):
    original_overrides = app.dependency_overrides.copy()

    app.dependency_overrides[get_db] = lambda: fake_db

    if authenticated:
        app.dependency_overrides[get_current_user] = create_fake_user

    return original_overrides

class FakeQuery:
    def __init__(self, model, foods):
        self.model = model
        self.foods = foods
        self.conditions = []

    def filter(self, *conditions):
        self.conditions.extend(conditions)
        return self

    def _matches(self, item):
        for condition in self.conditions:
            field = condition.left.key
            value = condition.right.value

            if getattr(item, field) != value:
                return False

        return True

    def first(self):
        for item in self.foods:
            if self._matches(item):
                return item
        return None


class FakeDB:
    def __init__(self):
        self.foods = []

    def query(self, model):
        if model is Food:
            return FakeQuery(model, self.foods)
        raise AssertionError(f"Model tidak didukung: {model}")

    def add(self, food):
        self.foods.append(food)

    def commit(self):
        pass

    def refresh(self, food):
        pass


def create_fake_user():
    return User(
        id=1,
        email="creator@example.com",
        name="Test Creator",
        hashed_password="fake-hash",
        role="KREATOR",
        is_active=True,
    )


def recipe_payload(name):
    return {
        "name": name,
        "region": "Indonesia",
        "tags": ["daerah"],
        "emoji": "ðŸ²",
        "description": "Resep makanan Indonesia",
        "gradientFrom": "#ffffff",
        "gradientTo": "#eeeeee",
        "ingredients": ["Bahan 1", "Bahan 2"],
        "steps": ["Langkah 1", "Langkah 2"],
    }



def test_create_food_generates_slug_automatically():
    fake_db = FakeDB()
    original_overrides = setup_dependencies(fake_db)

    try:
        response = TestClient(app).post(
            "/api/foods",
            json=recipe_payload("Nasi Goreng"),
        )
    finally:
        app.dependency_overrides = original_overrides

    assert response.status_code == 201
    assert response.json()["slug"] == "nasi-goreng"


def test_create_food_generates_unique_slug_for_duplicate_name():
    fake_db = FakeDB()
    original_overrides = setup_dependencies(fake_db)

    try:
        response1 = TestClient(app).post(
            "/api/foods",
            json=recipe_payload("Nasi Goreng"),
        )
        response2 = TestClient(app).post(
            "/api/foods",
            json=recipe_payload("Nasi Goreng"),
        )
    finally:
        app.dependency_overrides = original_overrides

    assert response1.status_code == 201
    assert response2.status_code == 201
    assert response1.json()["slug"] == "nasi-goreng"
    assert response2.json()["slug"] == "nasi-goreng-2"


def test_get_food_uses_slug():
    food = Food(
    id=1,
    slug="nasi-goreng",
    name="Nasi Goreng",
    region="Indonesia",
    tags=["daerah"],
    emoji="ðŸš",
    description="Nasi goreng sederhana",
    gradient_from="#ffffff",
    gradient_to="#eeeeee",
    ingredients=["Nasi", "Telur"],
    steps=["Siapkan bahan", "Goreng nasi"],
)

    fake_db = FakeDB()
    fake_db.foods.append(food)
    original_overrides = setup_dependencies(
        fake_db,
        authenticated=False,
    )

    try:
        response = TestClient(app).get("/api/foods/nasi-goreng")
    finally:
        app.dependency_overrides = original_overrides

    assert response.status_code == 200
    assert response.json()["slug"] == "nasi-goreng"
