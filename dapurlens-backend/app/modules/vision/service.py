from fastapi import HTTPException
from sqlalchemy.orm import Session

from ...models import Food
from ...vision import recognize_food
from ..recipes.service import to_food_out
from .schemas import RecognitionOut


async def run_recognition(
    image_bytes: bytes,
    content_type: str,
    db: Session,
) -> RecognitionOut:
    known_foods = [
        {"slug": food.slug, "name": food.name}
        for food in db.query(Food).all()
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

    best_slug = result.get("best_match_slug")
    confidence = result.get("confidence", 0.0)

    if not best_slug or confidence < 0.4:
        candidates = []

        for alt in result.get("alternatives", []):
            food = (
                db.query(Food)
                .filter(Food.slug == alt.get("slug"))
                .first()
            )

            if food:
                candidates.append(
                    {
                        "slug": food.slug,
                        "name": food.name,
                        "confidence": alt.get("confidence", 0.0),
                    }
                )

        return RecognitionOut(
            matched=False,
            confidence=confidence,
            candidates=candidates,
            message=(
                "Tidak yakin dengan hasilnya. Berikut beberapa kemungkinan:"
                if candidates
                else (
                    "Makanan tidak dikenali. Coba foto dari sudut lain "
                    "atau pencahayaan lebih baik."
                )
            ),
        )

    food = db.query(Food).filter(Food.slug == best_slug).first()

    if not food:
        return RecognitionOut(
            matched=False,
            confidence=0.0,
            message="Makanan tidak dikenali",
        )

    return RecognitionOut(
        matched=True,
        food=to_food_out(food),
        confidence=confidence,
    )
