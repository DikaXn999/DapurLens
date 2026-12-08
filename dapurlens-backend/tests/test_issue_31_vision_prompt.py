
from app.vision import _build_prompt


def test_prompt_requests_up_to_three_alternatives_in_all_confidence_conditions():
    prompt = _build_prompt(
        [
            {"name": "Arsik Ikan Mas", "slug": "arsik"},
            {"name": "Soto", "slug": "soto"},
        ]
    )

    assert "maksimal 3 item pada SEMUA kondisi confidence" in prompt
    assert "baik tinggi maupun rendah" in prompt
    assert "berbeda dari best_match_slug" in prompt
    assert "hanya boleh berasal dari daftar" in prompt
    assert "gunakan array kosong" in prompt


def test_prompt_includes_available_food_list():
    prompt = _build_prompt(
        [
            {"name": "Arsik Ikan Mas", "slug": "arsik"},
            {"name": "Soto", "slug": "soto"},
        ]
    )

    assert "Arsik Ikan Mas (slug: arsik)" in prompt
    assert "Soto (slug: soto)" in prompt
