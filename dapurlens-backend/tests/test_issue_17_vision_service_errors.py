
import asyncio
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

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
    ]
    return db


def test_gemini_429_returns_quota_http_error(mock_db, monkeypatch):
    def raise_quota_error(*args):
        error = Exception("Quota exceeded")
        error.code = 429
        raise error

    monkeypatch.setattr(
        service,
        "recognize_food",
        raise_quota_error,
    )

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(
            service.run_recognition(b"image", "image/jpeg", mock_db)
        )

    assert exc_info.value.status_code == 429
    assert "Kuota" in exc_info.value.detail


def test_gemini_temporary_error_returns_502(mock_db, monkeypatch):
    def raise_temporary_error(*args):
        error = Exception("Service unavailable")
        error.code = 503
        raise error

    monkeypatch.setattr(
        service,
        "recognize_food",
        raise_temporary_error,
    )

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(
            service.run_recognition(b"image", "image/jpeg", mock_db)
        )

    assert exc_info.value.status_code == 502
    assert exc_info.value.detail == "Gagal memproses gambar, coba lagi"
