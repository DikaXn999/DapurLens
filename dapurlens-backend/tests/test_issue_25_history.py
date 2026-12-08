from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.database import get_db
from app.gateway.dependencies import get_current_user
from app.main import app
from app.modules.vision import service
from app.modules.vision.schemas import FoodDetectionSummaryOut


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = lambda: MagicMock()
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def logged_in(client):
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=1)


def test_history_requires_login(client):
    assert client.get("/api/food-detections").status_code == 401


def test_detail_requires_login(client):
    assert client.get("/api/food-detections/1").status_code == 401


def test_history_list_shape(client, logged_in, monkeypatch):
    items = [
        FoodDetectionSummaryOut(id=2, image_id=6, status="MATCHED", confidence=0.9),
        FoodDetectionSummaryOut(id=1, image_id=5, status="NOT_RECOGNIZED"),
    ]
    monkeypatch.setattr(service, "list_detections", lambda **kw: items)

    res = client.get("/api/food-detections")

    assert res.status_code == 200
    assert [d["id"] for d in res.json()] == [2, 1]


def test_history_passes_current_user_id(client, logged_in, monkeypatch):
    captured = {}

    def fake(**kw):
        captured.update(kw)
        return []

    monkeypatch.setattr(service, "list_detections", fake)
    client.get("/api/food-detections?limit=5&offset=10")

    assert captured["user_id"] == 1
    assert captured["limit"] == 5
    assert captured["offset"] == 10


def test_history_invalid_limit(client, logged_in):
    assert client.get("/api/food-detections?limit=0").status_code == 422


def test_detail_not_owner_returns_404():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None

    with pytest.raises(HTTPException) as exc:
        service.get_detection_for_owner(detection_id=99, user_id=1, db=db)

    assert exc.value.status_code == 404