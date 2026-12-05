import json
import os
import time

from google import genai
from google.genai import types

# Nama model Gemini berganti cukup cepat (model lama dipensiunkan, yang baru
# keluar). Makanya dibuat bisa diganti lewat environment variable tanpa
# ubah kode. Cek daftar model yang aktif & gratis di aistudio.google.com.
MODEL = os.getenv("VISION_MODEL", "gemini-3.6-flash")

# Opsional: tingkat "berpikir" model (MINIMAL / LOW / MEDIUM / HIGH). Gemini
# 3.6 Flash berpikir secara default, yang bisa memperlambat respons. Untuk
# mengenali foto makanan, tingkat rendah biasanya sudah cukup dan lebih cepat.
# Kosongkan (default) = pakai pengaturan bawaan Google. Contoh di .env:
#   VISION_THINKING_LEVEL=LOW
THINKING_LEVEL = os.getenv("VISION_THINKING_LEVEL", "").strip().upper()


def _build_prompt(known_foods: list[dict]) -> str:
    food_list = "\n".join(f"- {f['name']} (slug: {f['slug']})" for f in known_foods)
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
Isi "alternatives" maksimal 3 item, hanya kalau confidence best_match di bawah 0.6 (supaya user punya pilihan lain kalau sistem tidak yakin)."""


def _build_config() -> types.GenerateContentConfig:
    kwargs = {"response_mime_type": "application/json"}
    if THINKING_LEVEL:
        kwargs["thinking_config"] = types.ThinkingConfig(thinking_level=THINKING_LEVEL)
    return types.GenerateContentConfig(**kwargs)



def recognize_food(image_bytes: bytes, media_type: str, known_foods: list[dict]) -> dict:
    """
    Kirim foto ke Gemini dan cocokkan dengan resep database.
    Retry otomatis hingga 3 kali jika Gemini mengalami error 503.
    """
    client = genai.Client()

    max_attempts = 3

    for attempt in range(max_attempts):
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

            raw_text = (response.text or "").strip()

            try:
                return json.loads(raw_text)
            except json.JSONDecodeError:
                return {
                    "best_match_slug": None,
                    "confidence": 0.0,
                    "alternatives": [],
                    "reasoning": "Gagal memproses hasil",
                }

        except Exception as exc:
            error_code = getattr(exc, "code", None)

            if error_code == 503 and attempt < max_attempts - 1:
                delay = 2 ** attempt

                print(
                    f"[vision] Gemini sedang sibuk (503). "
                    f"Percobaan {attempt + 1}/{max_attempts}. "
                    f"Mencoba lagi dalam {delay} detik..."
                )

                time.sleep(delay)
                continue

            raise
