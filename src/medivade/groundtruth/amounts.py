"""Amounts, days and spans written the ways a patient writes them (harder language, Kaan
2026-10-18)."""

import random

from medivade.finance import format_tl

ONES = (
    "", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
    "nineteen",
)  # fmt: skip
TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")


def _below_hundred(n: int) -> str:
    if n < 20:
        return ONES[n]
    tens, ones = divmod(n, 10)
    return TENS[tens] + (f"-{ONES[ones]}" if ones else "")


def _below_thousand(n: int) -> list[str]:
    hundreds, rest = divmod(n, 100)
    said = [ONES[hundreds], "hundred"] if hundreds else []
    return said + ([_below_hundred(rest)] if rest else [])


def words(n: int) -> str:
    """A whole number below a million in English words: 3750 is 'three thousand seven hundred
    fifty'."""
    if not 0 < n < 1_000_000:
        raise ValueError(f"{n} is outside 1..999999")
    thousands, rest = divmod(n, 1000)
    said = [*_below_thousand(thousands), "thousand"] if thousands else []
    return " ".join(said + _below_thousand(rest))


def amount_text(kurus: int, rng: random.Random) -> str:
    """One of: '3,750 TL', '3.75k TL', 'three thousand seven hundred fifty lira', '3750 lira'."""
    lira, rest = divmod(kurus, 100)
    if rest or lira >= 1_000_000:
        return format_tl(kurus)
    styles = ["digits", "plain"]
    if lira >= 1000:
        styles.append("k")
    if lira > 0:
        styles.append("words")
    style = rng.choice(styles)
    if style == "plain":
        return f"{lira} lira"
    if style == "words":
        return f"{words(lira)} lira"
    if style == "k":
        return f"{lira / 1000:g}k TL"
    return format_tl(kurus)


def ordinal(day: int) -> str:
    """A day of the month as English writes it: 1st, 2nd, 3rd, 4th, 11th, 21st."""
    suffix = "th" if 10 <= day % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(day % 10, "th")
    return f"{day}{suffix}"


def months(n: int) -> str:
    return f"{n} month" if n == 1 else f"{n} months"
