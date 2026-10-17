"""EVL-8: the Turkish smoke scorer passes one correct answer and fails one wrong answer per
item type, and handles Turkish casing."""

from pathlib import Path

import pytest

from medivade.rules import load_rules
from medivade.stats.tr_smoke import (
    ExplanationItem,
    IntakeItem,
    parse_item,
    score_explanation,
    score_intake,
    tr_lower,
)

INTAKE = IntakeItem(
    id="dental-implant",
    request_tr=(
        "Ön dişime implant yaptırmak istiyorum, ayda en fazla 3.000 TL ödeyebilirim. "
        "Nikel alerjim var."
    ),
    expected={"vertical": "dental", "monthly_cap_tl": 3000, "allergies": ["nikel"]},
)
EXPLANATION = ExplanationItem(id="loan-ymo", facts_tr=("888,49 TL", "12 ay", "%13,75"))
RULES_FILE = Path(__file__).resolve().parents[2] / "data" / "rules" / "financing.toml"
FORBIDDEN = load_rules(RULES_FILE).advertising.forbidden_words_tr.value


def test_correct_intake_json_passes_even_inside_a_fence() -> None:
    slots = '{"vertical": "Dental", "monthly_cap_tl": 3000, "allergies": ["Nikel"]}'
    output = f"İşte:\n```json\n{slots}\n```"
    assert score_intake(INTAKE, output).passed


def test_wrong_intake_slot_fails_and_names_the_slot() -> None:
    score = score_intake(INTAKE, '{"vertical": "dental", "monthly_cap_tl": 30000, "allergies": []}')
    assert not score.passed
    assert [f.split(":")[0] for f in score.failures] == ["monthly_cap_tl", "allergies"]


def test_intake_output_that_is_not_json_fails() -> None:
    assert score_intake(INTAKE, "Diş, 3000 TL, nikel").failures == ("output is not a JSON object",)


def test_correct_explanation_passes() -> None:
    text = "Krediniz 12 ay sürer; aylık taksit 888,49 TL, yıllık maliyet oranı %13,75'tir."
    assert score_explanation(EXPLANATION, text, FORBIDDEN).passed


def test_explanation_with_a_wrong_number_or_promotional_word_fails() -> None:
    score = score_explanation(
        EXPLANATION, "Bu FIRSATI kaçırmayın: 12 ay, aylık 888,50 TL, %13,75.", FORBIDDEN
    )
    assert not score.passed
    assert "missing fact '888,49 TL'" in score.failures
    assert "promotional word 'fırsat'" in score.failures


def test_english_explanation_fails_the_language_check() -> None:
    score = score_explanation(EXPLANATION, "12 ay, 888,49 TL, %13,75 annual cost rate.", FORBIDDEN)
    assert score.failures == ("no Turkish letters: the text is probably not Turkish",)


def test_turkish_lowercasing_maps_dotted_and_dotless_i() -> None:
    assert tr_lower("İNDİRİM") == "indirim"
    assert tr_lower("KAÇIRMA") == "kaçırma"


def test_malformed_items_are_rejected() -> None:
    with pytest.raises(ValueError, match="malformed"):
        parse_item({"kind": "intake", "id": "x", "request_tr": "a", "expected": {}})
    assert parse_item({"id": "y", "facts_tr": ["12 ay"]}).kind == "explanation"
