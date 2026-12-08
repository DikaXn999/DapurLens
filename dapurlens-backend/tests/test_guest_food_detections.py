import os
from io import BytesIO
from unittest.mock import AsyncMock, MagicMock, patch

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("SECRET_KEY", "test-secret-key-for-unit-test")

from fastapi.testclient import TestClient  # noqa: E402

from app.database import get_db  # noqa: E402
from app.gateway.middleware import GuestIPRateLimitMiddleware  # noqa: E402
from app.main import app  # noqa: E402


def _override_get_db():
    mock_session = MagicMock()
    yield mock_session


def _find_rate_limit_middleware():
    current = app.middleware_stack
    while current is not None:
        if isinstance(current, GuestIPRateLimitMiddleware):
            return current
        current = getattr(current, "app", None)
    return None


def test_guest_food_detection_tanpa_token_dan_tidak_simpan_db():
    app.dependency_overrides[get_db] = _override_get_db

    mw = _find_rate_limit_middleware()
    orig_max = mw.max_requests if mw is not None else None
    if mw is not None:
        mw._hits.clear()
        mw.max_requests = 10

    fake_recognition = {
        "status": "MATCHED",
        "matched": True,
        "confidence": 0.92,
        "message": "Makanan berhasil dikenali!",
        "guestRemaining": None,
        "candidates": [],
        "food": {
            "slug": "nasi-goreng",
            "name": "Nasi Goreng",
            "region": "Indonesia",
            "tags": ["viral"],
            "emoji": "🍳",
            "description": "Nasi goreng rumahan",
            "gradientFrom": "#FDE68A",
            "gradientTo": "#F59E0B",
            "ingredients": ["Nasi putih", "Kecap manis"],
            "steps": ["Tumis bumbu", "Masukkan nasi"],
            "ownerId": None,
        },
    }

    try:
        with patch(
            "app.modules.vision.router.service.analyze_image",
            new=AsyncMock(return_value=(fake_recognition, None, {})),
        ) as mock_analyze:
            client = TestClient(app)
            files = {
                "image": ("nasgor.jpg", BytesIO(b"fake-image-bytes"), "image/jpeg")
            }
            res = client.post("/api/guest/food-detections", files=files)

        assert res.status_code == 200
        assert res.json()["status"] == "MATCHED"
        mock_analyze.assert_awaited_once()
    finally:
        if mw is not None and orig_max is not None:
            mw.max_requests = orig_max
        app.dependency_overrides.clear()


def test_guest_rate_limit_mengembalikan_429_saat_batas_terlampaui():
    app.dependency_overrides[get_db] = _override_get_db

    mw = _find_rate_limit_middleware()
    assert mw is not None, "GuestIPRateLimitMiddleware belum terpasang di app"

    orig_max = mw.max_requests
    orig_window = mw.window_seconds
    mw._hits.clear()
    mw.max_requests = 2
    mw.window_seconds = 60

    fake_recognition = {
        "status": "NOT_RECOGNIZED",
        "matched": False,
        "confidence": 0.1,
        "message": "Belum dikenali",
        "guestRemaining": None,
        "candidates": [],
        "food": None,
    }
    headers = {"X-Forwarded-For": "203.0.113.50"}

    try:
        with patch(
            "app.modules.vision.router.service.analyze_image",
            new=AsyncMock(return_value=(fake_recognition, None, {})),
        ):
            client = TestClient(app)

            for _ in range(2):
                files = {"image": ("test.jpg", BytesIO(b"img"), "image/jpeg")}
                ok_res = client.post(
                    "/api/guest/food-detections",
                    files=files,
                    headers=headers,
                )
                assert ok_res.status_code == 200

            files = {"image": ("test.jpg", BytesIO(b"img"), "image/jpeg")}
            limited_res = client.post(
                "/api/guest/food-detections",
                files=files,
                headers=headers,
            )

        assert limited_res.status_code == 429
    finally:
        mw.max_requests = orig_max
        mw.window_seconds = orig_window
        mw._hits.clear()
        app.dependency_overrides.clear()