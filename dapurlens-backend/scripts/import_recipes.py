import argparse
import sys
from pathlib import Path

from openpyxl import load_workbook
from sqlalchemy.exc import SQLAlchemyError

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.database import Base, SessionLocal, engine
from app.models import Ingredient, Recipe, RecipeStep
from app.utils import slugify

EXCEL_PATH = BACKEND_DIR.parent / "DapurLens_50_Resep_Khas-Daerah.xlsx"
SHEET_NAME = "Data Resep"
DEFAULT_EMOJI = "\U0001F37D\uFE0F"

GRADIENTS = [
    ("#DCEBD8", "#B7D8AE"),
    ("#E9D6C2", "#CBA98A"),
    ("#E4E9EF", "#C3CEDA"),
    ("#FDEBC0", "#F6D493"),
    ("#F3C9C2", "#E39C90"),
]

# Periode Viral bersifat opsional.
REQUIRED_COLUMNS = [
    "Nama Makanan",
    "Asal Daerah",
    "Viral?",
    "Khas Daerah?",
    "Deskripsi Singkat",
    "Bahan-bahan",
    "Langkah Memasak",
    "Emoji (opsional)",
]


def clean_text(value):
    if value is None:
        return ""
    return str(value).strip()


def split_lines(value):
    if not value:
        return []

    return [
        line.strip()
        for line in str(value).splitlines()
        if line.strip()
    ]


def is_yes(value):
    return clean_text(value).lower() == "ya"


def validate_row(row):
    errors = []

    # Validasi kolom wajib.
    for column in REQUIRED_COLUMNS:
        if not clean_text(row.get(column)):
            errors.append(f"Kolom '{column}' kosong")

    # Validasi bahan dan langkah memasak.
    ingredients = split_lines(row.get("Bahan-bahan"))
    steps = split_lines(row.get("Langkah Memasak"))

    if not ingredients:
        errors.append("Daftar bahan kosong")

    if not steps:
        errors.append("Daftar langkah memasak kosong")

    # Validasi nama dan slug.
    name = clean_text(row.get("Nama Makanan"))

    if name and not slugify(name):
        errors.append(
            "Nama makanan tidak menghasilkan slug yang valid"
        )

    # Validasi kategori.
    for column in ["Viral?", "Khas Daerah?"]:
        value = clean_text(row.get(column)).lower()

        if value not in ["ya", "tidak"]:
            errors.append(
                f"Kolom '{column}' harus berisi 'Ya' atau 'Tidak'"
            )

    return errors


def read_recipes(excel_path):
    if not excel_path.exists():
        raise FileNotFoundError(
            f"File Excel tidak ditemukan: {excel_path}"
        )

    workbook = load_workbook(
        excel_path,
        read_only=True,
        data_only=True,
    )

    try:
        if SHEET_NAME not in workbook.sheetnames:
            raise ValueError(
                f"Sheet '{SHEET_NAME}' tidak ditemukan. "
                f"Sheet tersedia: {workbook.sheetnames}"
            )

        sheet = workbook[SHEET_NAME]
        rows = sheet.iter_rows(values_only=True)

        headers = next(rows, None)

        if not headers:
            raise ValueError("Sheet Excel kosong.")

        header_map = {
            clean_text(header): index
            for index, header in enumerate(headers)
            if header is not None
        }

        missing_columns = [
            column
            for column in REQUIRED_COLUMNS
            if column not in header_map
        ]

        if missing_columns:
            raise ValueError(
                f"Kolom wajib tidak ditemukan: {missing_columns}"
            )

        recipes = []

        for excel_row, values in enumerate(rows, start=2):
            row = {
                column: values[index]
                if index < len(values)
                else None
                for column, index in header_map.items()
            }

            # Lewati baris yang benar-benar kosong.
            if not any(clean_text(value) for value in row.values()):
                continue

            errors = validate_row(row)

            recipes.append({
                "row": excel_row,
                "data": row,
                "errors": errors,
            })

        return recipes

    finally:
        workbook.close()


def build_tags(row):
    tags = []

    if is_yes(row["Viral?"]):
        tags.append("viral")

    if is_yes(row["Khas Daerah?"]):
        tags.append("daerah")

    return tags


def import_recipes(excel_path, commit=False):
    recipes = read_recipes(excel_path)

    valid_rows = [
        item for item in recipes
        if not item["errors"]
    ]

    invalid_rows = [
        item for item in recipes
        if item["errors"]
    ]

    print(f"\nTotal baris resep: {len(recipes)}")
    print(f"Data valid: {len(valid_rows)}")
    print(f"Data tidak valid: {len(invalid_rows)}")

    for item in invalid_rows:
        print(f"\n[ERROR] Baris Excel {item['row']}")

        for error in item["errors"]:
            print(f"  - {error}")

    # Dry-run adalah mode default.
    if not commit:
        print("\n[DRY RUN] Database tidak diubah.")
        print("Gunakan --commit untuk menyimpan data.")
        return

    # Buat tabel yang belum tersedia.
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    imported = 0
    skipped = 0
    failed = 0

    try:
        # Ambil seluruh slug yang sudah ada.
        seen_slugs = {
            slug
            for (slug,) in db.query(Recipe.slug).all()
        }

        for item in valid_rows:
            row = item["data"]
            name = clean_text(row["Nama Makanan"])
            base_slug = slugify(name)

            # Lewati resep yang sudah tersedia.
            if base_slug in seen_slugs:
                print(f"[SKIP] Baris {item['row']}: {name}")
                skipped += 1
                continue

            # Buat slug unik jika terjadi benturan.
            slug = base_slug
            suffix = 2

            while slug in seen_slugs:
                slug = f"{base_slug}-{suffix}"
                suffix += 1

            try:
                # Gradient berdasarkan urutan baris Excel.
                gradient_from, gradient_to = GRADIENTS[
                    (item["row"] - 2) % len(GRADIENTS)
                ]

                recipe = Recipe(
                    slug=slug,
                    name=name,
                    region=clean_text(row["Asal Daerah"]),
                    tags=build_tags(row),
                    emoji=(
                        clean_text(row["Emoji (opsional)"])
                        or DEFAULT_EMOJI
                    ),
                    description=clean_text(row["Deskripsi Singkat"]),
                    gradient_from=gradient_from,
                    gradient_to=gradient_to,
                    is_viral=is_yes(row["Viral?"]),
                    is_regional=is_yes(row["Khas Daerah?"]),
                    view_count=0,
                    ingredient_items=[
                        Ingredient(
                            item_text=value,
                            sort_order=index,
                        )
                        for index, value in enumerate(
                            split_lines(row["Bahan-bahan"]),
                            start=1,
                        )
                    ],
                    recipe_steps=[
                        RecipeStep(
                            instruction=value,
                            step_number=index,
                        )
                        for index, value in enumerate(
                            split_lines(row["Langkah Memasak"]),
                            start=1,
                        )
                    ],
                )

                # Savepoint untuk setiap resep.
                with db.begin_nested():
                    db.add(recipe)
                    db.flush()

                seen_slugs.add(slug)
                imported += 1

                print(f"[OK] {name} -> {slug}")

            except SQLAlchemyError as error:
                failed += 1
                print(
                    f"[ERROR] Baris {item['row']}: "
                    f"{name} - {error}"
                )

        db.commit()

        print("\n========== HASIL IMPORT ==========")
        print(f"Berhasil : {imported}")
        print(f"Dilewati : {skipped}")
        print(f"Gagal    : {failed}")
        print("==================================")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(
        description=(
            "Import resep daerah dari Excel ke database DapurLens."
        )
    )

    parser.add_argument(
        "--file",
        type=Path,
        default=EXCEL_PATH,
        help="Lokasi file Excel resep.",
    )

    parser.add_argument(
        "--commit",
        action="store_true",
        help="Simpan resep ke database. Tanpa opsi ini hanya dry-run.",
    )

    args = parser.parse_args()

    try:
        import_recipes(args.file, commit=args.commit)

    except (
        FileNotFoundError,
        ValueError,
        SQLAlchemyError,
    ) as error:
        print(f"\n[GAGAL] {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()