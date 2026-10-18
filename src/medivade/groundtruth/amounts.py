"""Lira amounts written the ways a patient writes them (harder language, Kaan 2026-10-18)."""

import random

from medivade.finance import format_tl

ONES = ("", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz")
TENS = ("", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan")


def _below_thousand(n: int) -> list[str]:
    hundreds, rest = divmod(n, 100)
    words = []
    if hundreds:
        words += ([] if hundreds == 1 else [ONES[hundreds]]) + ["yüz"]
    tens, ones = divmod(rest, 10)
    return words + [w for w in (TENS[tens], ONES[ones]) if w]


def words_tr(n: int) -> str:
    """A whole number below a million in Turkish words: 3750 is 'üç bin yedi yüz elli'."""
    if not 0 < n < 1_000_000:
        raise ValueError(f"{n} is outside 1..999999")
    thousands, rest = divmod(n, 1000)
    words = []
    if thousands:
        words += ([] if thousands == 1 else _below_thousand(thousands)) + ["bin"]
    return " ".join(words + _below_thousand(rest))


def amount_tr(kurus: int, rng: random.Random) -> str:
    """One of: '3.750 TL', '3 bin 750 TL', 'üç bin yedi yüz elli lira', '3750 lira'."""
    lira, rest = divmod(kurus, 100)
    if rest or lira >= 1_000_000:
        return format_tl(kurus)
    styles = ["digits", "plain"]
    if lira >= 1000:
        styles.append("bin")
    if lira > 0:
        styles.append("words")
    style = rng.choice(styles)
    if style == "plain":
        return f"{lira} lira"
    if style == "words":
        return f"{words_tr(lira)} lira"
    if style == "bin":
        thousands, rest_lira = divmod(lira, 1000)
        return f"{thousands} bin {rest_lira} TL" if rest_lira else f"{thousands} bin TL"
    return format_tl(kurus)
