"""format_tl writes amounts the English way: commas between thousands, a point before kurus."""

import pytest

from medivade.finance import format_tl


@pytest.mark.parametrize(
    ("kurus", "text"),
    [
        (0, "0 TL"),
        (5, "0.05 TL"),
        (400_000, "4,000 TL"),
        (425_050, "4,250.50 TL"),
        (19_100_000, "191,000 TL"),
        (123_456_789, "1,234,567.89 TL"),
        (-150, "-1.50 TL"),
    ],
)
def test_amounts_read_the_english_way(kurus: int, text: str) -> None:
    assert format_tl(kurus) == text
