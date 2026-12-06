import importlib.util
from pathlib import Path

import pytest

from app.utils import slugify

BACKEND_DIR = Path(__file__).resolve().parent.parent
SCRIPT_PATH = BACKEND_DIR / "scripts" / "import_recipes.py"

spec = importlib.util.spec_from_file_location("import_recipes", SCRIPT_PATH)
import_recipes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(import_recipes)


@pytest.fixture(scope="module")
def recipes():
    if not import_recipes.EXCEL_PATH.exists():
        pytest.skip("File Excel resep tidak ditemukan")
    return import_recipes.read_recipes(import_recipes.EXCEL_PATH)


def test_at_least_30_valid_recipes(recipes):
    valid = [r for r in recipes if not r["errors"]]
    assert len(valid) >= 30


def test_no_invalid_rows(recipes):
    invalid = {r["row"]: r["errors"] for r in recipes if r["errors"]}
    assert invalid == {}


def test_every_recipe_has_ingredients_and_steps(recipes):
    for item in recipes:
        row = item["data"]
        name = row["Nama Makanan"]
        assert import_recipes.split_lines(row["Bahan-bahan"]), name
        assert import_recipes.split_lines(row["Langkah Memasak"]), name


def test_slugs_are_unique(recipes):
    slugs = [slugify(str(r["data"]["Nama Makanan"]).strip()) for r in recipes]
    assert len(slugs) == len(set(slugs))


def test_build_tags():
    row = {"Viral?": "Ya", "Khas Daerah?": "Tidak"}
    assert import_recipes.build_tags(row) == ["viral"]

    row = {"Viral?": "Tidak", "Khas Daerah?": "Ya"}
    assert import_recipes.build_tags(row) == ["daerah"]


def test_default_emoji_is_valid():
    assert import_recipes.DEFAULT_EMOJI == "\U0001F37D\uFE0F"