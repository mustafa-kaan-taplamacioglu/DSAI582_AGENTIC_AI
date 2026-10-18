"""Lira amounts in the forms a patient writes them."""

import random

import pytest

from medivade.groundtruth.amounts import amount_tr, words_tr


@pytest.mark.parametrize(
    ("n", "text"),
    [
        (1, "bir"),
        (100, "yüz"),
        (1000, "bin"),
        (1500, "bin beş yüz"),
        (3750, "üç bin yedi yüz elli"),
        (21_000, "yirmi bir bin"),
        (145_250, "yüz kırk beş bin iki yüz elli"),
    ],
)
def test_numbers_in_turkish_words(n: int, text: str) -> None:
    assert words_tr(n) == text


def test_an_amount_takes_each_form() -> None:
    rng = random.Random(0)
    forms = {amount_tr(375_000, rng) for _ in range(200)}
    assert forms == {"3.750 TL", "3750 lira", "3 bin 750 TL", "üç bin yedi yüz elli lira"}
    assert amount_tr(250_050, rng) == "2.500,50 TL"
