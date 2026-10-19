"""The statistics of prereg.md (EV-6): Wilson intervals, the exact McNemar test, Holm's
adjustment and Newcombe's interval for a paired difference of proportions.

All work on counts. For paired success (row P against row X over the same tasks), the four
cells are a = both succeed, b = P only, c = X only, d = neither.
"""

import math
from collections.abc import Sequence

from medivade.domain.base import Frozen

Z95 = 1.959963984540054
"""The two-sided 95% normal quantile."""


class Interval(Frozen):
    low: float
    high: float


class Paired(Frozen):
    """The four cells of a paired comparison of P (first) against X (second)."""

    both: int
    first_only: int
    second_only: int
    neither: int

    @property
    def n(self) -> int:
        return self.both + self.first_only + self.second_only + self.neither


def pair(first: Sequence[bool], second: Sequence[bool]) -> Paired:
    """The cells from two rows' successes on the same tasks, in the same order."""
    if len(first) != len(second):
        raise ValueError(f"{len(first)} against {len(second)} tasks: the rows must be paired")
    cells = list(zip(first, second, strict=True))
    return Paired(
        both=sum(1 for p, x in cells if p and x),
        first_only=sum(1 for p, x in cells if p and not x),
        second_only=sum(1 for p, x in cells if not p and x),
        neither=sum(1 for p, x in cells if not p and not x),
    )


def wilson(successes: int, n: int, z: float = Z95) -> Interval:
    """Wilson's score interval for a proportion (Wilson 1927)."""
    if not 0 <= successes <= n or n == 0:
        raise ValueError(f"{successes} of {n} is not a proportion")
    p = successes / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z / (1 + z * z / n) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return Interval(low=max(0.0, centre - half), high=min(1.0, centre + half))


def mcnemar_exact(cells: Paired) -> float:
    """Two-sided exact McNemar p-value: the discordant pairs as Binomial(b + c, 1/2)."""
    b, c = cells.first_only, cells.second_only
    m = b + c
    if m == 0:
        return 1.0
    tail = sum(math.comb(m, k) for k in range(min(b, c) + 1)) / (1 << m)
    return min(1.0, 2 * tail)


def holm(pvalues: Sequence[float]) -> list[float]:
    """Holm's step-down adjusted p-values, in the order given (Holm 1979)."""
    m = len(pvalues)
    order = sorted(range(m), key=lambda i: pvalues[i])
    adjusted = [0.0] * m
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvalues[i]))
        adjusted[i] = running
    return adjusted


def newcombe_paired(cells: Paired, z: float = Z95) -> Interval:
    """The 95% interval for p_first - p_second from paired data: Newcombe (1998), method 10,
    which combines the two marginal Wilson intervals with a continuity-corrected phi."""
    a, b, c, d = cells.both, cells.first_only, cells.second_only, cells.neither
    n = cells.n
    if n == 0:
        raise ValueError("no pairs")
    p1, p2 = (a + b) / n, (a + c) / n
    first, second = wilson(a + b, n, z), wilson(a + c, n, z)
    margins = (a + b) * (c + d) * (a + c) * (b + d)
    phi = 0.0
    if margins > 0:
        cross = a * d - b * c
        corrected = max(cross - n / 2, 0.0) if cross > 0 else cross
        phi = corrected / math.sqrt(margins)
    dl1, du1 = p1 - first.low, first.high - p1
    dl2, du2 = p2 - second.low, second.high - p2
    delta = math.sqrt(max(0.0, dl1 * dl1 - 2 * phi * dl1 * du2 + du2 * du2))
    epsilon = math.sqrt(max(0.0, du1 * du1 - 2 * phi * du1 * dl2 + dl2 * dl2))
    difference = p1 - p2
    return Interval(low=max(-1.0, difference - delta), high=min(1.0, difference + epsilon))
