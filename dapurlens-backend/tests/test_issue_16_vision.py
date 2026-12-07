import asyncio
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.modules.vision import service


def make_food(slug, name):
    return SimpleNamespace(
        slug=slug,
        name=name,
        region="Sumatera Utara",
        tags=["daerah"],
        emoji="🍲",
        description=f"Resep {name}",
        gradient_from="#ffffff",
	gradient_to="#eeeeee",
        ingredients=["Bahan 1"],
        steps=["Langkah 1"],
        owner_id=None,
    )


@pytest.fixture
def mock_db():
    db = MagicMock()
    db.query.return_value.all.return_value = [
        make_food("arsik", "Arsik Ikan Mas"),
        make_food("soto", "Soto"),
        make_food("rendang", "Rendang"),
        make_food("rawon", "Rawon"),
        make_food("gudeg", "Gudeg"),
    ]
    return db


def test_matched_when_confidence_at_least_60_percent(
    mock_db, monkeypatch
):
    monkeypatch.setattr(
        service,
        "recognize_food",
        lambda *args: {
            "best_match_slug": "arsik",
            "confidence": 0.95,
            "alternatives": [],
        },
    )

    result = asyncio.run(
        service.run_recognition(b"image", "image/jpeg", mock_db)
    )

    assert result.status == "MATCHED"
    assert result.matched is True
    assert result.food.slug == "arsik"


def test_uncertain_when_confidence_between_30_and_60_percent(
    mock_db, monkeypatch
):
    monkeypatch.setattr(
        service,
        "recognize_food",
        lambda *args: {
            "best_match_slug": "arsik",
            "confidence": 0.45,
            "alternatives": [
                {"slug": "soto", "confidence": 0.35},
            ],
        },
    )

    result = asyncio.run(
        service.run_recognition(b"image", "image/jpeg", mock_db)
    )

    assert result.status == "UNCERTAIN"
    assert result.matched is False
    assert len(result.candidates) == 2
    assert result.candidates[0].slug == "arsik"


def test_not_recognized_below_30_percent(mock_db, monkeypatch):
    monkeypatch.setattr(
        service,
        "recognize_food",
        lambda *args: {
            "best_match_slug": "arsik",
            "confidence": 0.2,
            "alternatives": [],
        },
    )

    result = asyncio.run(
        service.run_recognition(b"image", "image/jpeg", mock_db)
    )

    assert result.status == "NOT_RECOGNIZED"
    assert result.matched is False
    assert result.candidates == []


def test_candidates_include_best_match_and_up_to_three_alternatives(
    mock_db, monkeypatch
):
    monkeypatch.setattr(
        service,
        "recognize_food",
        lambda *args: {
            "best_match_slug": "arsik",
            "confidence": 0.45,
            "alternatives": [
                {"slug": "soto", "confidence": 0.4},
                {"slug": "rendang", "confidence": 0.3},
                {"slug": "rawon", "confidence": 0.2},
                {"slug": "gudeg", "confidence": 0.1},
            ],
        },
    )

    result = asyncio.run(
        service.run_recognition(b"image", "image/jpeg", mock_db)
    )

    assert result.status == "UNCERTAIN"
    assert len(result.candidates) == 4
    assert result.candidates[0].slug == "arsik"
    assert [candidate.slug for candidate in result.candidates[1:]] == [
        "soto",
        "rendang",
        "rawon",
    ]

def test_invalid_best_slug_is_not_recognized(mock_db, monkeypatch):
    monkeypatch.setattr(
        service,
        "recognize_food",
        lambda *args: {
            "best_match_slug": "not-in-database",
            "confidence": 0.95,
            "alternatives": [],
        },
    )

    result = asyncio.run(
        service.run_recognition(b"image", "image/jpeg", mock_db)
    )

    assert result.status == "NOT_RECOGNIZED"
    assert result.food is None

def test_confidence_exactly_60_percent_is_matched(mock_db, monkeypatch):
    monkeypatch.setattr(
        service,
        "recognize_food",
        lambda *args: {
            "best_match_slug": "arsik",
            "confidence": 0.60,
            "alternatives": [],
        },
    )

    result = asyncio.run(
        service.run_recognition(b"image", "image/jpeg", mock_db)
    )

    assert result.status == "MATCHED"
    assert result.matched is True


def test_confidence_exactly_30_percent_is_uncertain(mock_db, monkeypatch):
    monkeypatch.setattr(
        service,
        "recognize_food",
        lambda *args: {
            "best_match_slug": "arsik",
            "confidence": 0.30,
            "alternatives": [],
        },
    )

    result = asyncio.run(
        service.run_recognition(b"image", "image/jpeg", mock_db)
    )

    assert result.status == "UNCERTAIN"
    assert result.matched is False
    assert len(result.candidates) == 1
