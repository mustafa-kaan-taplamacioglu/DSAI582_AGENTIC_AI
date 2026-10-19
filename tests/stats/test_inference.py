"""EV-6: the statistics of prereg.md against values derived by hand, against independent
computations (root-finding for Wilson, exact fractions for McNemar), and, for Newcombe's
paired interval, against its coverage in simulation."""

import math
import random
from fractions import Fraction

import pytest

from medivade.stats.inference import (
    Z95,
    Paired,
    holm,
    mcnemar_exact,
    newcombe_paired,
    pair,
    wilson,
)


def _score_bound(successes: int, n: int, upper: bool) -> float:
    """Where the score test's statistic equals z, by bisection: Wilson's definition."""
    p_hat = successes / n

    def excess(p: float) -> float:
        return (p_hat - p) ** 2 - Z95 * Z95 * p * (1 - p) / n

    lo, hi = (p_hat, 1.0) if upper else (0.0, p_hat)
    if excess(hi if upper else lo) <= 0:
        return hi if upper else lo
    for _ in range(200):
        mid = (lo + hi) / 2
        inside = excess(mid) <= 0
        if upper:
            lo, hi = (mid, hi) if inside else (lo, mid)
        else:
            lo, hi = (lo, mid) if inside else (mid, hi)
    return (lo + hi) / 2


@pytest.mark.parametrize(("successes", "n"), [(0, 10), (3, 10), (81, 263), (200, 200), (19, 22)])
def test_wilson_is_where_the_score_test_meets_its_bound(successes: int, n: int) -> None:
    found = wilson(successes, n)
    assert found.low == pytest.approx(_score_bound(successes, n, upper=False), abs=1e-9)
    assert found.high == pytest.approx(_score_bound(successes, n, upper=True), abs=1e-9)


def test_wilson_with_no_successes_has_the_textbook_upper_bound() -> None:
    assert wilson(0, 10).high == pytest.approx(Z95**2 / (10 + Z95**2), abs=1e-12)
    assert wilson(0, 10).low == 0.0


def _cells(b: int, c: int) -> Paired:
    return Paired(both=10, first_only=b, second_only=c, neither=5)


def test_mcnemar_exact_matches_the_binomial_by_hand() -> None:
    assert mcnemar_exact(_cells(1, 8)) == pytest.approx(20 / 512, abs=1e-15)
    assert mcnemar_exact(_cells(0, 0)) == 1.0
    assert mcnemar_exact(_cells(5, 5)) == 1.0
    rng = random.Random(0)
    for _ in range(50):
        b, c = rng.randint(0, 40), rng.randint(0, 40)
        m = b + c
        tail = sum((Fraction(math.comb(m, k), 2**m) for k in range(min(b, c) + 1)), Fraction(0))
        assert mcnemar_exact(_cells(b, c)) == pytest.approx(float(min(Fraction(1), 2 * tail)))


def test_holm_steps_down_as_in_the_textbook() -> None:
    assert holm([0.01, 0.04, 0.03, 0.005]) == pytest.approx([0.03, 0.06, 0.06, 0.02])
    assert holm([0.5, 0.9]) == pytest.approx([1.0, 1.0])
    assert holm([]) == []


def test_pairing_counts_the_four_cells_and_refuses_unpaired_rows() -> None:
    cells = pair([True, True, False, False, True], [True, False, True, False, False])
    assert (cells.both, cells.first_only, cells.second_only, cells.neither) == (1, 2, 1, 1)
    with pytest.raises(ValueError):
        pair([True], [True, False])


def test_newcombe_is_antisymmetric_and_holds_its_estimate() -> None:
    for a, b, c, d in [(150, 20, 5, 25), (0, 0, 0, 10), (5, 0, 7, 3), (60, 30, 30, 80)]:
        forward = newcombe_paired(Paired(both=a, first_only=b, second_only=c, neither=d))
        backward = newcombe_paired(Paired(both=a, first_only=c, second_only=b, neither=d))
        n = a + b + c + d
        assert forward.low <= (b - c) / n <= forward.high
        assert forward.low == pytest.approx(-backward.high)
        assert forward.high == pytest.approx(-backward.low)
        assert -1 <= forward.low <= forward.high <= 1


@pytest.mark.parametrize(("p_first", "p_second", "agree"), [(0.9, 0.75, 0.7), (0.8, 0.8, 0.9)])
def test_newcombe_covers_the_true_difference_about_95_percent_of_the_time(
    p_first: float, p_second: float, agree: float
) -> None:
    """200 paired tasks, as on test. `agree` places the chance both rows succeed between its
    least and greatest possible values, which sets the correlation."""
    rng = random.Random(1)
    least = max(0.0, p_first + p_second - 1)
    both = least + agree * (min(p_first, p_second) - least)
    probabilities = (both, p_first - both, p_second - both, 1 - p_first - p_second + both)
    covered = 0
    reps = 2_000
    for _ in range(reps):
        counts = [0, 0, 0, 0]
        for _ in range(200):
            counts[rng.choices(range(4), probabilities)[0]] += 1
        found = newcombe_paired(
            Paired(both=counts[0], first_only=counts[1], second_only=counts[2], neither=counts[3])
        )
        covered += found.low <= p_first - p_second <= found.high
    assert 0.93 <= covered / reps <= 0.98
