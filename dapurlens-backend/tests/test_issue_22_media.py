
from pathlib import Path

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.modules.media.storage import LocalStorageAdapter
from app.modules.media.service import MediaService


def test_storage_put_and_get(tmp_path):
    storage = LocalStorageAdapter(base_dir=tmp_path)
    image_bytes = b"gambar-dapur-lens"

    storage_key = storage.put(image_bytes, "image/jpeg")

    assert (tmp_path / storage_key).is_file()
    assert storage.get(storage_key) == image_bytes


def test_storage_delete(tmp_path):
    storage = LocalStorageAdapter(base_dir=tmp_path)

    storage_key = storage.put(b"gambar", "image/png")
    storage.delete(storage_key)

    assert not (tmp_path / storage_key).exists()


def test_storage_rejects_unsupported_format(tmp_path):
    storage = LocalStorageAdapter(base_dir=tmp_path)

    with pytest.raises(ValueError):
        storage.put(b"gambar", "image/gif")


def test_storage_rejects_empty_file(tmp_path):
    storage = LocalStorageAdapter(base_dir=tmp_path)

    with pytest.raises(ValueError):
        storage.put(b"", "image/jpeg")


def test_storage_rejects_invalid_key(tmp_path):
    storage = LocalStorageAdapter(base_dir=tmp_path)

    with pytest.raises(ValueError):
        storage.get("../secret.txt")


def test_storage_missing_file(tmp_path):
    storage = LocalStorageAdapter(base_dir=tmp_path)

    with pytest.raises(FileNotFoundError):
        storage.get("file-tidak-ada.jpg")


def test_get_image_for_owner_rejects_other_user(monkeypatch):
    service = MediaService()
    db = __import__("unittest.mock", fromlist=["MagicMock"]).MagicMock(
        spec=Session
    )

    db.query.return_value.filter.return_value.first.return_value = None

    with pytest.raises(HTTPException) as exc:
        service.get_image_for_owner(
            image_id=1,
            user_id=999,
            db=db,
        )

    assert exc.value.status_code == 404

def test_save_detection_history_matched(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import MagicMock

    from app.models import FoodDetection, DetectionCandidate
    from app.modules.vision.schemas import RecognitionOut
    from app.modules.vision import service as vision_service

    fake_image = SimpleNamespace(
        id=10,
        storage_key="gambar-test.jpg",
    )

    fake_media = MagicMock()
    fake_media.save_image.return_value = fake_image

    monkeypatch.setattr(
        vision_service,
        "MediaService",
        lambda: fake_media,
    )

    db = MagicMock()

    recipe = SimpleNamespace(
        id=5,
        slug="arsik",
    )

    recognition = RecognitionOut(
        status="MATCHED",
        matched=True,
        confidence=0.95,
        message="Makanan berhasil dikenali!",
    )

    vision_service.save_detection_history(
        image_bytes=b"gambar-test",
        content_type="image/jpeg",
        original_filename="arsik.jpg",
        user_id=1,
        best_food=recipe,
        recognition=recognition,
        foods_by_slug={"arsik": recipe},
        db=db,
    )

    fake_media.save_image.assert_called_once()

    added_objects = [
        call.args[0] for call in db.add.call_args_list
    ]

    assert any(
        isinstance(obj, FoodDetection)
        and obj.user_id == 1
        and obj.image_id == 10
        and obj.best_recipe_id == 5
        and obj.status == "MATCHED"
        for obj in added_objects
    )

    assert any(
        isinstance(obj, DetectionCandidate)
        and obj.recipe_id == 5
        and obj.confidence_score == 0.95
        for obj in added_objects
    )

    db.commit.assert_called_once()

def test_save_detection_history_uncertain(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import MagicMock

    from app.models import DetectionCandidate
    from app.modules.vision.schemas import (
        RecognitionCandidateOut,
        RecognitionOut,
    )
    from app.modules.vision import service as vision_service

    fake_media = MagicMock()
    fake_media.save_image.return_value = SimpleNamespace(
        id=20,
        storage_key="gambar-uncertain.jpg",
    )

    monkeypatch.setattr(
        vision_service,
        "MediaService",
        lambda: fake_media,
    )

    db = MagicMock()

    arsik = SimpleNamespace(id=5, slug="arsik")
    rendang = SimpleNamespace(id=6, slug="rendang")

    recognition = RecognitionOut(
        status="UNCERTAIN",
        matched=False,
        confidence=0.45,
        candidates=[
            RecognitionCandidateOut(
                slug="arsik",
                name="Arsik",
                confidence=0.45,
            ),
            RecognitionCandidateOut(
                slug="rendang",
                name="Rendang",
                confidence=0.35,
            ),
        ],
    )

    vision_service.save_detection_history(
        image_bytes=b"gambar-test",
        content_type="image/jpeg",
        original_filename="makanan.jpg",
        user_id=1,
        best_food=arsik,
        recognition=recognition,
        foods_by_slug={
            "arsik": arsik,
            "rendang": rendang,
        },
        db=db,
    )

    candidates = [
        call.args[0]
        for call in db.add.call_args_list
        if isinstance(call.args[0], DetectionCandidate)
    ]

    assert len(candidates) == 2
    assert {item.recipe_id for item in candidates} == {5, 6}
    assert db.commit.call_count == 1

def test_save_detection_history_not_recognized(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import MagicMock

    from app.models import FoodDetection, DetectionCandidate
    from app.modules.vision.schemas import RecognitionOut
    from app.modules.vision import service as vision_service

    fake_media = MagicMock()
    fake_media.save_image.return_value = SimpleNamespace(
        id=30,
        storage_key="gambar-tidak-dikenali.jpg",
    )

    monkeypatch.setattr(
        vision_service,
        "MediaService",
        lambda: fake_media,
    )

    db = MagicMock()

    recognition = RecognitionOut(
        status="NOT_RECOGNIZED",
        matched=False,
        confidence=0.15,
        candidates=[],
    )

    vision_service.save_detection_history(
        image_bytes=b"gambar-test",
        content_type="image/jpeg",
        original_filename="tidak-dikenali.jpg",
        user_id=1,
        best_food=None,
        recognition=recognition,
        foods_by_slug={},
        db=db,
    )

    added_objects = [
        call.args[0] for call in db.add.call_args_list
    ]

    detection = next(
        obj for obj in added_objects
        if isinstance(obj, FoodDetection)
    )

    assert detection.user_id == 1
    assert detection.image_id == 30
    assert detection.best_recipe_id is None
    assert detection.status == "NOT_RECOGNIZED"

    assert not any(
        isinstance(obj, DetectionCandidate)
        for obj in added_objects
    )

    db.commit.assert_called_once()

def test_save_detection_history_cleans_up_when_commit_fails(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import MagicMock

    from app.modules.vision.schemas import RecognitionOut
    from app.modules.vision import service as vision_service

    fake_media = MagicMock()
    fake_media.save_image.return_value = SimpleNamespace(
        id=40,
        storage_key="gambar-gagal.jpg",
    )

    monkeypatch.setattr(
        vision_service,
        "MediaService",
        lambda: fake_media,
    )

    db = MagicMock()
    db.commit.side_effect = [RuntimeError("Database error"), None]

    recognition = RecognitionOut(
        status="NOT_RECOGNIZED",
        matched=False,
        confidence=0.1,
        candidates=[],
    )

    with pytest.raises(RuntimeError):
        vision_service.save_detection_history(
            image_bytes=b"gambar-test",
            content_type="image/jpeg",
            original_filename="gagal.jpg",
            user_id=1,
            best_food=None,
            recognition=recognition,
            foods_by_slug={},
            db=db,
        )

    fake_media.storage.delete.assert_called_once_with(
        "gambar-gagal.jpg"
    )
    db.rollback.assert_called_once()
    db.query.assert_called_once()
    assert db.commit.call_count == 2