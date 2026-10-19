"""The solver's instalment bound holds for the schedule rules.check recomputes: no month of
finance.amortisation_schedule exceeds the rounded-up level payment plus the rounding margin."""

import math
import random
from decimal import Decimal

from medivade.finance import amortisation_schedule
from medivade.solver import SCALE, annuity_factor_scaled, rounding_margin_kurus

TAXES = (Decimal("0.15"), Decimal("0.10"))


def test_no_instalment_exceeds_the_solver_bound() -> None:
    rng = random.Random(0)
    worst_slack = math.inf
    for _ in range(3_000):
        principal = rng.randint(1_000, 50_000_000)
        rate = rng.choice((0, 199, 249, 299, 349, 499))
        term = rng.choice((2, 3, 6, 9, 12, 18, 24, 36))
        taxes = rng.choice(((), TAXES)) if rate else ()
        rows = amortisation_schedule(principal, Decimal(rate) / 10_000, term, taxes)
        level = math.ceil(annuity_factor_scaled(rate, term, taxes) * principal / SCALE)
        bound = level + rounding_margin_kurus(rate, term, taxes)
        worst_slack = min(worst_slack, bound - max(row.payment for row in rows))
    assert worst_slack >= 0


def test_the_margin_grows_with_term_rate_and_taxes() -> None:
    assert rounding_margin_kurus(0, 9) == 4
    assert rounding_margin_kurus(349, 36, TAXES) > rounding_margin_kurus(349, 36)
    assert rounding_margin_kurus(349, 36) > rounding_margin_kurus(349, 12)
    # By hand: gross rate g = 3.49% x 1.25 = 4.3625%; per-month rounding 0.5 x 1.25 + 2 x 0.5
    # = 1.625 kurus; sum of g^j for j = 1..35 is about 82.71; (0.5 + 1.625) x 82.71 + 1.625 is
    # about 177.38, so 178 kurus.
    assert rounding_margin_kurus(349, 36, TAXES) == 178
