import json
import os
import time

import httpx2
from google import genai
from google.genai import types

MODEL = os.getenv("VISION_MODEL", "gemini-3.6-flash")
THINKING_LEVEL = os.getenv("VISION_THINKING_LEVEL", "").strip().upper()

MAX_ATTEMPTS = 2
RETRYABLE_STATUS_CODES = {408, 500, 502, 503, 504}

BLOCKED_FINISH_REASONS = {
    "SAFETY",
    "BLOCKLIST",
    "PROHIBITED_CONTENT",
    "IMAGE_SAFETY",
    "IMAGE_PROHIBITED_CONTENT",
}


def _build_prompt(known_foods: list[dict]) -> str:
    food_list = "\n".join(
        f"- {food['name']} (slug: {food['slug']})"
        for food in known_foods
    )

    return f"""Kamu adalah asisten yang mengenali masakan Indonesia dari foto.

Berikut daftar masakan yang TERSEDIA di database aplikasi (HANYA cocokkan ke salah satu dari daftar ini, jangan menyebut nama di luar daftar):
{food_list}

Lihat foto yang diberikan, lalu balas dalam format JSON seperti ini:
{{
  "best_match_slug": "<slug dari daftar di atas yang paling cocok, atau null kalau tidak ada yang mirip sama sekali>",
  "confidence": <angka 0.0 - 1.0, seberapa yakin kamu>,
  "alternatives": [
    {{"slug": "<slug lain yang mungkin>", "confidence": <angka 0.0-1.0>}}
  ],
  "reasoning": "<alasan singkat 1 kalimat>"
}}

Kalau foto itu bukan makanan sama sekali, atau makanannya jelas tidak ada hubungannya dengan daftar di atas, set best_match_slug jadi null dan confidence jadi 0.
Isi "alternatives" maksimal 3 item pada SEMUA kondisi confidence,
baik tinggi maupun rendah. Setiap alternatif harus menggunakan slug
yang berbeda dari best_match_slug dan hanya boleh berasal dari daftar
masakan yang tersedia. Jika tidak ada alternatif yang relevan,
gunakan array kosong."""

def _build_config() -> types.GenerateContentConfig:
    kwargs = {"response_mime_type": "application/json"}

    if THINKING_LEVEL:
        kwargs["thinking_config"] = types.ThinkingConfig(
            thinking_level=THINKING_LEVEL
        )

    return types.GenerateContentConfig(**kwargs)


def _not_recognized() -> dict:
    return {
        "best_match_slug": None,
        "confidence": 0.0,
        "alternatives": [],
        "reasoning": "Gagal memproses hasil",
    }


def _reason_name(reason) -> str:
    if reason is None:
        return ""

    return getattr(reason, "name", str(reason).split(".")[-1]).upper()


def _is_blocked_response(response) -> bool:
    prompt_feedback = getattr(response, "prompt_feedback", None)
    block_reason = getattr(prompt_feedback, "block_reason", None)

    if block_reason is not None:
        reason_name = _reason_name(block_reason)
        if reason_name not in {"", "UNSPECIFIED", "BLOCK_REASON_UNSPECIFIED"}:
            return True

    candidates = getattr(response, "candidates", None) or []

    if not candidates:
        return False

    finish_reason = getattr(candidates[0], "finish_reason", None)

    return _reason_name(finish_reason) in BLOCKED_FINISH_REASONS


def recognize_food(
    image_bytes: bytes,
    media_type: str,
    known_foods: list[dict],
) -> dict:
    """
    Kirim foto ke Gemini dan cocokkan dengan resep database.

    Error sementara dan timeout dicoba ulang maksimal satu kali.
    Error 429 diteruskan agar service dapat memberikan pesan kuota.
    Respons kosong, terblokir, atau bukan JSON object menjadi hasil
    NOT_RECOGNIZED.
    """
    client = genai.Client()

    for attempt in range(MAX_ATTEMPTS):
        try:
            response = client.models.generate_content(
                model=MODEL,
                contents=[
                    types.Part.from_bytes(
                        data=image_bytes,
                        mime_type=media_type,
                    ),
                    _build_prompt(known_foods),
                ],
                config=_build_config(),
            )

            if _is_blocked_response(response):
                return _not_recognized()

            raw_text = (response.text or "").strip()

            if not raw_text:
                return _not_recognized()

            try:
                result = json.loads(raw_text)
            except json.JSONDecodeError:
                return _not_recognized()

            if not isinstance(result, dict):
                return _not_recognized()

            return result

        except Exception as exc:
            error_code = getattr(exc, "code", None)

            is_timeout = isinstance(
                exc,
                (httpx2.TimeoutException, TimeoutError),
            )
            is_retryable_status = error_code in RETRYABLE_STATUS_CODES

            should_retry = is_timeout or is_retryable_status

            if should_retry and attempt < MAX_ATTEMPTS - 1:
                print(
                    "[vision] Gemini mengalami error sementara. "
                    f"Percobaan {attempt + 1}/{MAX_ATTEMPTS}. "
                    "Mencoba kembali..."
                )
                time.sleep(1)
                continue

            raise

    return _not_recognized()
