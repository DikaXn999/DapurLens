from pathlib import Path
import argparse

from openpyxl import load_workbook

from app.database import Base, SessionLocal, engine
from app.models import Food
from app.utils import slugify


EXCEL_PATH = (
    Path(__file__).resolve().parent.parent
    / "DapurLens_50_Resep_Khas-Daerah.xlsx"
)

SHEET_NAME = "Data Resep"

# Menggunakan palet warna yang sudah dipakai seed lama.
GRADIENTS = [
    ("#DCEBD8", "#B7D8AE"),
    ("#E9D6C2", "#CBA98A"),
    ("#E4E9EF", "#C3CEDA"),
    ("#FDEBC0", "#F6D493"),
    ("#F3C9C2", "#E39C90"),
]


def split_lines(value):
    if not value:
        return []

    return [
        line.strip()
        for line in str(value).splitlines()
        if line.strip()
    ]


def is_yes(value):
    return str(value).strip().lower() == "ya"


def load_recipes():
    if not EXCEL_PATH.exists():
        raise FileNotFoundError(f"File Excel tidak ditemukan: {EXCEL_PATH}")

    workbook = load_workbook(EXCEL_PATH, read_only=True, data_only=True)

    try:
        if SHEET_NAME not in workbook.sheetnames:
            raise ValueError(f"Sheet '{SHEET_NAME}' tidak ditemukan.")

        sheet = workbook[SHEET_NAME]

        expected_headers = [
            "Nama Makanan",
            "Asal Daerah",
            "Viral?",
            "Khas Daerah?",
            "Deskripsi Singkat",
            "Bahan-bahan",
            "Langkah Memasak",
            "Emoji (opsional)",
            "Periode Viral",
        ]

        headers = [cell.value for cell in sheet[1]]

        if headers != expected_headers:
            raise ValueError(
                f"Header Excel tidak sesuai.\n"
                f"Ditemukan: {headers}"
            )

        recipes = []
        seen_slugs = set()

        for row_number, row in enumerate(
            sheet.iter_rows(min_row=2, values_only=True),
            start=2,
        ):
            if not any(value is not None for value in row):
                continue

            name = str(row[0] or "").strip()
            region = str(row[1] or "").strip()
            viral = str(row[2] or "").strip()
            regional = str(row[3] or "").strip()
            description = str(row[4] or "").strip()
            ingredients = split_lines(row[5])
            steps = split_lines(row[6])
            emoji = str(row[7] or "").strip() or "🍽️"

            if not all([name, region, description, ingredients, steps]):
                raise ValueError(
                    f"Data wajib kosong pada baris Excel {row_number}."
                )

            if viral.lower() not in ("ya", "tidak"):
                raise ValueError(
                    f"Nilai Viral? tidak valid pada baris {row_number}."
                )

            if regional.lower() not in ("ya", "tidak"):
                raise ValueError(
                    f"Nilai Khas Daerah? tidak valid pada baris {row_number}."
                )

            slug = slugify(name)

            if not slug:
                raise ValueError(
                    f"Slug kosong untuk '{name}' pada baris {row_number}."
                )

            if slug in seen_slugs:
                raise ValueError(f"Slug duplikat dalam Excel: {slug}")

            seen_slugs.add(slug)

            tags = []

            if is_yes(row[2]):
                tags.append("viral")

            if is_yes(row[3]):
                tags.append("daerah")

            gradient_from, gradient_to = GRADIENTS[
                (row_number - 2) % len(GRADIENTS)
            ]

            recipes.append(
                Food(
                    slug=slug,
                    name=name,
                    region=region,
                    tags=tags,
                    emoji=emoji,
                    description=description,
                    gradient_from=gradient_from,
                    gradient_to=gradient_to,
                    ingredients=ingredients,
                    steps=steps,
                )
            )

        return recipes

    finally:
        workbook.close()


def run(dry_run=False):
    recipes = load_recipes()

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        existing_slugs = {
            result[0] for result in db.query(Food.slug).all()
        }

        missing = [
            recipe
            for recipe in recipes
            if recipe.slug not in existing_slugs
        ]

        skipped = len(recipes) - len(missing)

        print(f"Total resep dalam Excel : {len(recipes)}")
        print(f"Sudah ada di database   : {skipped}")
        print(f"Belum ada               : {len(missing)}")

        if dry_run:
            print("\nDRY RUN: tidak ada resep yang ditambahkan. Tabel yang belum tersedia dapat dibuat.")
            return

        db.add_all(missing)
        db.commit()

        total = db.query(Food).count()

        print(f"\nBerhasil menambahkan    : {len(missing)} resep")
        print(f"Total resep database    : {total}")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Import resep DapurLens dari Excel."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulasi import tanpa mengubah database.",
    )

    args = parser.parse_args()
    run(dry_run=args.dry_run)

