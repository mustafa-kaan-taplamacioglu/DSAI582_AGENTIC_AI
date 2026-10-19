"""Lira amounts in the forms a patient writes them."""

import random

import pytest

from medivade.groundtruth.amounts import amount_text, words


@pytest.mark.parametrize(
    ("n", "text"),
    [
        (1, "one"),
        (100, "one hundred"),
        (1000, "one thousand"),
        (1500, "one thousand five hundred"),
        (3750, "three thousand seven hundred fifty"),
        (21_000, "twenty-one thousand"),
        (145_250, "one hundred forty-five thousand two hundred fifty"),
    ],
)
def test_numbers_in_english_words(n: int, text: str) -> None:
    assert words(n) == text


def test_an_amount_takes_each_form() -> None:
    rng = random.Random(0)
    forms = {amount_text(375_000, rng) for _ in range(200)}
    assert forms == {"3,750 TL", "3750 lira", "3.75k TL", "three thousand seven hundred fifty lira"}
    assert {amount_text(400_000, rng) for _ in range(200)} >= {"4k TL"}
    assert amount_text(250_050, rng) == "2,500.50 TL"
