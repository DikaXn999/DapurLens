import argparse
import json
import os
import sys
import time
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

from dotenv import load_dotenv
from openpyxl import load_workbook

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

load_dotenv(BACKEND_DIR / "app" / ".env")

from app.utils import slugify
from app.vision import MODEL, recognize_food

DEFAULT_ZIP = Path(r"D:\Downloads\20 Foto Makanan.zip")
DEFAULT_EXCEL = BACKEND_DIR.parent / "DapurLens_50_Resep_Khas-Daerah.xlsx"
DEFAULT_OUTPUT = Path.home() / "Downloads" / "DapurLens-Issue31-evaluation.json"

THRESHOLDS = [
    {"name": "production", "match": 0.6, "uncertain": 0.3},
    {"name": "experimental", "match": 0.9, "uncertain": 0.3},
]

IMAGE_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}


def load_foods(excel_path):
    workbook = load_workbook(
        excel_path, read_only=True, data_only=True
    )
    try:
        sheet = workbook["Data Resep"]
        rows = sheet.iter_rows(values_only=True)
        headers = next(rows)
        name_index = headers.index("Nama Makanan")

        foods = []
        seen = set()

        for row in rows:
            name = str(row[name_index] or "").strip()
            if not name:
                continue

            slug = slugify(name)
            if slug in seen:
                raise ValueError(f"Slug resep duplikat: {slug}")

            seen.add(slug)
            foods.append({"name": name, "slug": slug})

        if not foods:
            raise ValueError("Tidak ada resep yang ditemukan.")

        return foods
    finally:
        workbook.close()

def get_status(response, match_threshold, uncertain_threshold, known_slugs):
    best = response.get("best_match_slug")

    try:
        confidence = float(response.get("confidence", 0.0) or 0.0)
    except (TypeError, ValueError):
        confidence = 0.0

    if not 0.0 <= confidence <= 1.0:
        confidence = 0.0

    best_valid = best in known_slugs

    if best_valid and confidence >= match_threshold:
        status = "MATCHED"
    elif confidence < uncertain_threshold or not best_valid:
        status = "NOT_RECOGNIZED"
    else:
        status = "UNCERTAIN"

    valid_alternatives = []
    seen_slugs = {best} if best_valid else set()

    alternatives = response.get("alternatives", [])
    if not isinstance(alternatives, list):
        alternatives = []

    for item in alternatives:
        if not isinstance(item, dict):
            continue

        slug = item.get("slug")
        if slug not in known_slugs or slug in seen_slugs:
            continue

        try:
            alt_confidence = float(item.get("confidence", 0.0) or 0.0)
        except (TypeError, ValueError):
            continue

        if not 0.0 <= alt_confidence <= 1.0:
            continue

        valid_alternatives.append(slug)
        seen_slugs.add(slug)

        if len(valid_alternatives) == 3:
            break

    model_candidates = (
        ([best] if best_valid else []) + valid_alternatives
    )

    if status == "MATCHED":
        app_candidates = [best]
    elif status == "UNCERTAIN":
        app_candidates = model_candidates
    else:
        app_candidates = []

    return {
        "status": status,
        "confidence": confidence,
        "model_candidates": model_candidates,
        "app_candidates": app_candidates,
    }

def evaluate(records, known_slugs, threshold):
    completed = [r for r in records if r.get("status") == "completed"]
    counts = {
        "MATCHED": 0,
        "UNCERTAIN": 0,
        "NOT_RECOGNIZED": 0,
    }

    top1_correct = 0
    top4_correct = 0
    app_candidates_correct = 0

    for record in completed:
        response = record["response"]
        expected = record["expected_slug"]
        result = get_status(
            response,
            threshold["match"],
            threshold["uncertain"],
            known_slugs,
        )

        counts[result["status"]] += 1

        if response.get("best_match_slug") == expected:
            top1_correct += 1
        if expected in result["model_candidates"]:
            top4_correct += 1
        if expected in result["app_candidates"]:
            app_candidates_correct += 1

    total = len(completed)

    def percentage(value):
        return round(value / total * 100, 2) if total else 0

    return {
        "threshold": threshold,
        "completed_photos": total,
        "status_counts": counts,
        "top1_correct": top1_correct,
        "top1_accuracy_percent": percentage(top1_correct),
        "top4_model_correct": top4_correct,
        "top4_model_accuracy_percent": percentage(top4_correct),
        "app_candidates_correct": app_candidates_correct,
        "app_candidates_accuracy_percent": percentage(app_candidates_correct),
    }


def save_output(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    temporary.replace(path)


def main():
    parser = argparse.ArgumentParser(
        description="Evaluasi baseline Vision DapurLens Issue #31."
    )
    parser.add_argument("--zip", type=Path, default=DEFAULT_ZIP)
    parser.add_argument("--excel", type=Path, default=DEFAULT_EXCEL)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()

    if not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError(
            "GEMINI_API_KEY tidak ditemukan. Periksa app/.env."
        )

    if not args.zip.exists():
        raise FileNotFoundError(args.zip)

    if not args.excel.exists():
        raise FileNotFoundError(args.excel)

    foods = load_foods(args.excel)
    known_slugs = {food["slug"] for food in foods}
    known_foods = foods

    with ZipFile(args.zip) as archive:
        members = sorted(
            name for name in archive.namelist()
            if Path(name).suffix.lower() in IMAGE_TYPES
        )

        if not members:
            raise ValueError("Tidak ada foto yang didukung di ZIP.")

        for member in members:
            parts = PurePosixPath(member).parts
            if len(parts) < 3:
                raise ValueError(f"Struktur folder tidak valid: {member}")

            expected_slug = slugify(parts[-2])
            if expected_slug not in known_slugs:
                raise ValueError(
                    f"Kategori tidak ada di katalog resep: {parts[-2]}"
                )

    if args.output.exists():
        payload = json.loads(args.output.read_text(encoding="utf-8"))
        if payload.get("archive") != str(args.zip.resolve()):
            raise ValueError(
                "File hasil sebelumnya berasal dari ZIP berbeda."
            )
        if payload.get("model") != MODEL:
            raise ValueError(
                "Model berbeda dari hasil sebelumnya. Gunakan output baru."
            )
    else:
        payload = {
            "issue": 31,
            "archive": str(args.zip.resolve()),
            "excel": str(args.excel.resolve()),
            "model": MODEL,
            "known_food_count": len(foods),
            "known_foods": foods,
            "planned_photo_count": len(members),
            "results": [],
        }

    results = payload.setdefault("results", [])
    completed_paths = {
        r["archive_path"]
        for r in results
        if r.get("status") == "completed"
    }

    remaining = [
        member for member in members
        if member not in completed_paths
    ]
    remaining = remaining[:max(0, args.limit - len(completed_paths))]

    print(f"Model: {MODEL}")
    print(f"Kandidat resep: {len(foods)}")
    print(f"Foto dalam ZIP: {len(members)}")
    print(f"Sudah berhasil: {len(completed_paths)}")
    print(f"Akan diproses: {len(remaining)}")
    print(f"Output: {args.output}")

    quota_exhausted = False

    with ZipFile(args.zip) as archive:
        for index, member in enumerate(remaining, start=1):
            parts = PurePosixPath(member).parts
            expected_name = parts[-2]
            expected_slug = slugify(expected_name)
            extension = Path(member).suffix.lower()
            media_type = IMAGE_TYPES[extension]

            print(f"\n[{index}/{len(remaining)}] {expected_name} - {Path(member).name}")

            try:
                image_bytes = archive.read(member)
                started = time.perf_counter()

                response = recognize_food(
                    image_bytes,
                    media_type,
                    known_foods,
                )
                elapsed = round(time.perf_counter() - started, 3)

                record = {
                    "archive_path": member,
                    "expected_name": expected_name,
                    "expected_slug": expected_slug,
                    "status": "completed",
                    "elapsed_seconds": elapsed,
                    "response": response,
                }

                print(
                    f"  Selesai: {response.get('best_match_slug')} "
                    f"(confidence={response.get('confidence')}, "
                    f"{elapsed}s)"
                )

            except Exception as error:
                error_code = getattr(error, "code", None)
                error_text = str(error).upper()
                is_quota = (
                    error_code == 429
                    or "429" in error_text
                    or "RESOURCE_EXHAUSTED" in error_text
                    or "QUOTA" in error_text
                )

                record = {
                    "archive_path": member,
                    "expected_name": expected_name,
                    "expected_slug": expected_slug,
                    "status": (
                        "quota_exhausted" if is_quota else "error"
                    ),
                    "error_type": type(error).__name__,
                    "error_code": error_code,
                }

                print(f"  Gagal: {type(error).__name__}")

                if is_quota:
                    print("  Kuota terdeteksi habis. Pengujian dihentikan.")
                    quota_exhausted = True

            results[:] = [
                r for r in results
                if r.get("archive_path") != member
            ]
            results.append(record)

            for threshold in THRESHOLDS:
                payload.setdefault("evaluations", {})[
                    threshold["name"]
                ] = evaluate(results, known_slugs, threshold)

            payload["quota_exhausted"] = quota_exhausted
            save_output(args.output, payload)

            if quota_exhausted:
                break

    print("\n========== HASIL SEMENTARA ==========")
    for name, evaluation in payload.get("evaluations", {}).items():
        print(
            f"{name}: {evaluation['completed_photos']} foto, "
            f"top-1 {evaluation['top1_accuracy_percent']}%, "
            f"top-4 {evaluation['top4_model_accuracy_percent']}%, "
            f"app candidates {evaluation['app_candidates_accuracy_percent']}%"
        )

    print(f"\nFile hasil: {args.output}")
    print("Foto yang sudah selesai tidak akan dipanggil ulang saat dilanjutkan.")


if __name__ == "__main__":
    main()
