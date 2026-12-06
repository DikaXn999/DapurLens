from types import SimpleNamespace
from datetime import datetime

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from unittest.mock import MagicMock

from app.main import app
from app.database import get_db
from app.gateway.dependencies import get_current_user
from app.modules.media.router import MediaService
from app.modules.vision import service
from app.modules.vision.schemas import FoodDetectionOut


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = lambda: MagicMock()
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def logged_in(client):
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=1)


def test_upload_returns_image_id(client, logged_in, monkeypatch):
    fake = SimpleNamespace(
        id=5, uploader_id=1, original_filename="a.png",
        content_type="image/png", created_at=datetime.now(),
    )
    monkeypatch.setattr(MediaService, "save_image", lambda self, **kw: fake)

    res = client.post(
        "/api/images", files={"image": ("a.png", b"x", "image/png")}
    )

    assert res.status_code == 201
    assert res.json()["image_id"] == 5


def test_upload_requires_login(client):
    res = client.post(
        "/api/images", files={"image": ("a.png", b"x", "image/png")}
    )
    assert res.status_code == 401


def test_food_detection_requires_login(client):
    res = client.post("/api/food-detections", json={"image_id": 1})
    assert res.status_code == 401


def test_food_detection_success_shape(client, logged_in, monkeypatch):
    async def fake(image_id, user_id, db):
        return FoodDetectionOut(
            id=9, image_id=image_id, status="NOT_RECOGNIZED",
            confidence=0.1, candidates=[], message="x",
        )

    monkeypatch.setattr(service, "run_food_detection", fake)

    res = client.post("/api/food-detections", json={"image_id": 5})
    body = res.json()

    assert res.status_code == 201
    for key in ("status", "confidence", "best_recipe", "candidates"):
        assert key in body


def test_food_detection_image_not_found(client, logged_in, monkeypatch):
    async def fake(image_id, user_id, db):
        raise HTTPException(status_code=404, detail="Foto tidak ditemukan")

    monkeypatch.setattr(service, "run_food_detection", fake)

    res = client.post("/api/food-detections", json={"image_id": 999})
    assert res.status_code == 404


def test_food_detection_invalid_body(client, logged_in):
    res = client.post("/api/food-detections", json={"image_id": "abc"})
    assert res.status_code == 422