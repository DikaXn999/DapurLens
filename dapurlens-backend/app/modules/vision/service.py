import os

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ...models import (
    DetectionCandidate,
    FoodDetection,
    Image,
    Recipe,
)
from ...vision import recognize_food
from ..media.service import MediaService
from ..recipes.service import to_food_out
from .schemas import (
    FoodDetectionOut,
    FoodDetectionSummaryOut,
    RecognitionCandidateOut,
    RecognitionOut,
)

MATCH_THRESHOLD = float(os.getenv("VISION_MATCH_THRESHOLD", "0.6"))
UNCERTAIN_THRESHOLD = float(os.getenv("VISION_UNCERTAIN_THRESHOLD", "0.3"))
MAX_CANDIDATES = 4

MATCH_THRESHOLD = 0.6
UNCERTAIN_THRESHOLD = 0.3
MAX_CANDIDATES = 3

DETECTION_MESSAGES = {
    "MATCHED": "Makanan berhasil dikenali!",
    "UNCERTAIN": (
        "Kami belum sepenuhnya yakin. "
        "Apakah salah satu makanan ini yang kamu maksud?"
    ),
    "NOT_RECOGNIZED": (
        "Makanan belum dapat dikenali. "
        "Coba foto dari sudut lain atau cari resep secara manual."
    ),
}

if not (
    0 <= UNCERTAIN_THRESHOLD < MATCH_THRESHOLD <= 1
):
    raise ValueError(
        "VISION thresholds harus memenuhi "
        "0 <= VISION_UNCERTAIN_THRESHOLD < VISION_MATCH_THRESHOLD <= 1"
    )

def save_detection_history(
    image_bytes: bytes,
    content_type: str,
    original_filename: str | None,
    user_id: int,
    best_food: Recipe | None,
    recognition: RecognitionOut,
    foods_by_slug: dict,
    db: Session,
) -> None:
    """Menyimpan foto dan riwayat deteksi milik pengguna."""

    media_service = MediaService()

    image = media_service.save_image(
        file_bytes=image_bytes,
        content_type=content_type,
        uploader_id=user_id,
        original_filename=original_filename,
        db=db,
    )

    try:
        detection = FoodDetection(
            user_id=user_id,
            image_id=image.id,
            best_recipe_id=best_food.id if best_food else None,
            status=recognition.status,
            confidence_score=recognition.confidence,
        )

        db.add(detection)
        db.flush()

        # Simpan kandidat terbaik untuk status MATCHED.
        if recognition.status == "MATCHED" and best_food:
            db.add(
                DetectionCandidate(
                    detection_id=detection.id,
                    recipe_id=best_food.id,
                    confidence_score=recognition.confidence,
                )
            )

        # Simpan seluruh kandidat untuk status UNCERTAIN.
        elif recognition.status == "UNCERTAIN":
            for candidate in recognition.candidates:
                recipe = foods_by_slug.get(candidate.slug)

                if recipe:
                    db.add(
                        DetectionCandidate(
                            detection_id=detection.id,
                            recipe_id=recipe.id,
                            confidence_score=candidate.confidence,
                        )
                    )

        db.commit()

    except Exception:
        db.rollback()

        # Bersihkan file dan metadata foto jika penyimpanan deteksi gagal.
        try:
            media_service.storage.delete(image.storage_key)
        except (OSError, ValueError):
            pass

        try:
            db.query(Image).filter(Image.id == image.id).delete(
                synchronize_session=False
            )
            db.commit()
        except Exception:
            db.rollback()

        raise


async def analyze_image(
    image_bytes: bytes,
    content_type: str,
    db: Session,
) -> tuple[RecognitionOut, Recipe | None, dict]:
    """Menganalisis foto tanpa menyimpan apa pun ke database."""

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
        error_code = getattr(exc, "code", None)

        if error_code == 429:
            print("[vision] Kuota Gemini habis (429).")
            raise HTTPException(
                status_code=429,
                detail=(
                    "Kuota pemindaian AI sedang habis. "
                    "Silakan coba lagi nanti."
                ),
            ) from exc

        print(f"[vision] Gagal memanggil API recognition: {exc}")
        raise HTTPException(
            status_code=502,
            detail="Gagal memproses gambar, coba lagi",
        ) from exc

    try:
        confidence = float(result.get("confidence", 0.0) or 0.0)
    except (TypeError, ValueError):
        confidence = 0.0

    if not 0.0 <= confidence <= 1.0:
        confidence = 0.0

    foods_by_slug = {food.slug: food for food in foods}

    best_slug = result.get("best_match_slug")
    best_food = foods_by_slug.get(best_slug) if best_slug else None

    if best_food and confidence >= MATCH_THRESHOLD:
        recognition = RecognitionOut(
            status="MATCHED",
            matched=True,
            food=to_food_out(best_food),
            confidence=confidence,
            message=DETECTION_MESSAGES["MATCHED"],
        )

    elif confidence < UNCERTAIN_THRESHOLD or not best_food:
        recognition = RecognitionOut(
            status="NOT_RECOGNIZED",
            matched=False,
            confidence=confidence,
            candidates=[],
            message=DETECTION_MESSAGES["NOT_RECOGNIZED"],
        )

    else:
        candidates = []
        seen_slugs = set()

        candidates.append(
            {
                "slug": best_food.slug,
                "name": best_food.name,
                "confidence": confidence,
            }
        )
        seen_slugs.add(best_food.slug)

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
                alt_confidence = float(
                    alt.get("confidence", 0.0) or 0.0
                )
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

        recognition = RecognitionOut(
            status="UNCERTAIN",
            matched=False,
            confidence=confidence,
            candidates=candidates,
            message=DETECTION_MESSAGES["UNCERTAIN"],
        )

    return recognition, best_food, foods_by_slug


async def run_recognition(
    image_bytes: bytes,
    content_type: str,
    db: Session,
    user_id: int | None = None,
    original_filename: str | None = None,
) -> RecognitionOut:
    """Dipakai /api/vision/recognize. Perilakunya sama seperti sebelumnya."""

    recognition, best_food, foods_by_slug = await analyze_image(
        image_bytes, content_type, db
    )

    # Riwayat hanya disimpan untuk pengguna yang sudah login.
    if user_id is not None:
        save_detection_history(
            image_bytes=image_bytes,
            content_type=content_type,
            original_filename=original_filename,
            user_id=user_id,
            best_food=best_food,
            recognition=recognition,
            foods_by_slug=foods_by_slug,
            db=db,
        )

    return recognition


def save_detection_for_image(
    image_id: int,
    user_id: int,
    best_food: Recipe | None,
    recognition: RecognitionOut,
    foods_by_slug: dict,
    db: Session,
) -> FoodDetection:
    """Menyimpan riwayat deteksi untuk foto yang SUDAH tersimpan.

    Berbeda dari save_detection_history: foto tidak disimpan ulang dan
    tidak dihapus jika penyimpanan deteksi gagal.
    """

    try:
        detection = FoodDetection(
            user_id=user_id,
            image_id=image_id,
            best_recipe_id=best_food.id if best_food else None,
            status=recognition.status,
            confidence_score=recognition.confidence,
        )
        db.add(detection)
        db.flush()

        if recognition.status == "MATCHED" and best_food:
            db.add(
                DetectionCandidate(
                    detection_id=detection.id,
                    recipe_id=best_food.id,
                    confidence_score=recognition.confidence,
                )
            )
        elif recognition.status == "UNCERTAIN":
            for candidate in recognition.candidates:
                recipe = foods_by_slug.get(candidate.slug)
                if recipe:
                    db.add(
                        DetectionCandidate(
                            detection_id=detection.id,
                            recipe_id=recipe.id,
                            confidence_score=candidate.confidence,
                        )
                    )

        db.commit()
        db.refresh(detection)
        return detection

    except Exception:
        db.rollback()
        raise


async def run_food_detection(
    image_id: int,
    user_id: int,
    db: Session,
) -> FoodDetectionOut:
    """Mendeteksi makanan dari foto milik pengguna lalu menyimpan riwayatnya."""

    # Melempar 404 jika foto tidak ada atau bukan milik pengguna.
    image, image_bytes = MediaService().get_image_content_for_owner(
        image_id=image_id,
        user_id=user_id,
        db=db,
    )

    recognition, best_food, foods_by_slug = await analyze_image(
        image_bytes, image.content_type, db
    )

    detection = save_detection_for_image(
        image_id=image.id,
        user_id=user_id,
        best_food=best_food,
        recognition=recognition,
        foods_by_slug=foods_by_slug,
        db=db,
    )

    if recognition.status == "MATCHED" and best_food:
        candidates = [
            RecognitionCandidateOut(
                slug=best_food.slug,
                name=best_food.name,
                confidence=recognition.confidence,
            )
        ]
    else:
        candidates = recognition.candidates

    best_recipe = (
        to_food_out(best_food)
        if best_food and recognition.status != "NOT_RECOGNIZED"
        else None
    )

    return FoodDetectionOut(
        id=detection.id,
        image_id=image.id,
        status=recognition.status,
        confidence=recognition.confidence,
        best_recipe=best_recipe,
        candidates=candidates,
        message=recognition.message,
        created_at=getattr(detection, "created_at", None),
    )


def list_detections(
    user_id: int,
    db: Session,
    limit: int = 20,
    offset: int = 0,
) -> list[FoodDetectionSummaryOut]:
    """Daftar riwayat deteksi milik pengguna, terbaru dulu."""

    detections = (
        db.query(FoodDetection)
        .filter(FoodDetection.user_id == user_id)
        .order_by(FoodDetection.id.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    recipe_ids = {d.best_recipe_id for d in detections if d.best_recipe_id}
    recipes = {}

    if recipe_ids:
        recipes = {
            recipe.id: recipe
            for recipe in db.query(Recipe)
            .filter(Recipe.id.in_(recipe_ids))
            .all()
        }

    items = []

    for detection in detections:
        recipe = (
            recipes.get(detection.best_recipe_id)
            if detection.status != "NOT_RECOGNIZED"
            else None
        )

        items.append(
            FoodDetectionSummaryOut(
                id=detection.id,
                image_id=detection.image_id,
                status=detection.status,
                confidence=float(detection.confidence_score or 0),
                best_recipe_slug=recipe.slug if recipe else None,
                best_recipe_name=recipe.name if recipe else None,
                created_at=getattr(detection, "created_at", None),
            )
        )

    return items


def get_detection_for_owner(
    detection_id: int,
    user_id: int,
    db: Session,
) -> FoodDetectionOut:
    """Detail satu riwayat deteksi, hanya untuk pemiliknya."""

    detection = (
        db.query(FoodDetection)
        .filter(
            FoodDetection.id == detection_id,
            FoodDetection.user_id == user_id,
        )
        .first()
    )

    if detection is None:
        raise HTTPException(
            status_code=404,
            detail="Riwayat deteksi tidak ditemukan",
        )

    rows = (
        db.query(DetectionCandidate, Recipe)
        .join(Recipe, Recipe.id == DetectionCandidate.recipe_id)
        .filter(DetectionCandidate.detection_id == detection.id)
        .order_by(DetectionCandidate.confidence_score.desc())
        .all()
    )

    candidates = [
        RecognitionCandidateOut(
            slug=recipe.slug,
            name=recipe.name,
            confidence=float(candidate.confidence_score or 0),
        )
        for candidate, recipe in rows
    ]

    best_recipe = None

    if detection.best_recipe_id and detection.status != "NOT_RECOGNIZED":
        best = (
            db.query(Recipe)
            .filter(Recipe.id == detection.best_recipe_id)
            .first()
        )
        best_recipe = to_food_out(best) if best else None

    return FoodDetectionOut(
        id=detection.id,
        image_id=detection.image_id,
        status=detection.status,
        confidence=float(detection.confidence_score or 0),
        best_recipe=best_recipe,
        candidates=candidates,
        message=DETECTION_MESSAGES.get(detection.status, ""),
        created_at=getattr(detection, "created_at", None),
    )