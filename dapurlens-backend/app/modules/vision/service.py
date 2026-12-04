from fastapi import HTTPException
from sqlalchemy.orm import Session

from ...models import Recipe
from ...vision import recognize_food
from ..recipes.service import to_food_out
from .schemas import RecognitionOut


MATCH_THRESHOLD = 0.6
UNCERTAIN_THRESHOLD = 0.3
MAX_CANDIDATES = 3


async def run_recognition(
    image_bytes: bytes,
    content_type: str,
    db: Session,
) -> RecognitionOut:
    foods = db.query(Recipe).all()

    known_foods = [
        {"slug": food.slug, "name": food.name}
        for food in foods
    ]

    if not known_foods:
        raise HTTPException(
            status_code=503,
            detail="Belum ada data resep di database untuk dicocokkan",
        )

    try:
        result = recognize_food(
            image_bytes,
            content_type,
            known_foods,
        )
    except Exception as exc:
        print(f"[vision] Gagal memanggil API recognition: {exc}")
        raise HTTPException(
            status_code=502,
            detail="Gagal memproses gambar, coba lagi",
        )

    # Pastikan confidence berada dalam rentang 0–1.
    try:
        confidence = float(result.get("confidence", 0.0) or 0.0)
    except (TypeError, ValueError):
        confidence = 0.0

    if not 0.0 <= confidence <= 1.0:
        confidence = 0.0

    # Siapkan lookup resep agar kandidat hanya berasal dari database.
    foods_by_slug = {food.slug: food for food in foods}

    best_slug = result.get("best_match_slug")
    best_food = foods_by_slug.get(best_slug) if best_slug else None

    # MATCHED: hasil utama memiliki confidence minimal 60%.
    if best_food and confidence >= MATCH_THRESHOLD:
        return RecognitionOut(
            status="MATCHED",
            matched=True,
            food=to_food_out(best_food),
            confidence=confidence,
            message="Makanan berhasil dikenali!",
        )

    # NOT_RECOGNIZED: confidence di bawah 30% atau tidak ada
    # resep utama yang valid di database.
    if confidence < UNCERTAIN_THRESHOLD or not best_food:
        return RecognitionOut(
            status="NOT_RECOGNIZED",
            matched=False,
            confidence=confidence,
            candidates=[],
            message=(
                "Makanan belum dapat dikenali. "
                "Coba foto dari sudut lain atau cari resep secara manual."
            ),
        )

    # UNCERTAIN: confidence 30% sampai kurang dari 60%.
    candidates = []
    seen_slugs = set()

    # Masukkan prediksi terbaik terlebih dahulu.
    candidates.append(
        {
            "slug": best_food.slug,
            "name": best_food.name,
            "confidence": confidence,
        }
    )
    seen_slugs.add(best_food.slug)

    # Tambahkan alternatif valid dari database.
    for alt in result.get("alternatives", []):
        if len(candidates) >= MAX_CANDIDATES:
            break

        if not isinstance(alt, dict):
            continue

        slug = alt.get("slug")
        food = foods_by_slug.get(slug) if slug else None

        if not food or food.slug in seen_slugs:
            continue

        try:
            alt_confidence = float(alt.get("confidence", 0.0) or 0.0)
        except (TypeError, ValueError):
            continue

        if not 0.0 <= alt_confidence <= 1.0:
            continue

        candidates.append(
            {
                "slug": food.slug,
                "name": food.name,
                "confidence": alt_confidence,
            }
        )
        seen_slugs.add(food.slug)

    return RecognitionOut(
        status="UNCERTAIN",
        matched=False,
        confidence=confidence,
        candidates=candidates,
        message="Kami belum sepenuhnya yakin. Apakah salah satu makanan ini yang kamu maksud?",
    )

