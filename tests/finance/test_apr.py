"""AGT-5: annual cost rate (YMO) by the internal-rate-of-return formula of Regulation 29363,
Annex 1, with equal months."""

from decimal import Decimal

import pytest

from medivade.finance import annual_cost_rate


def test_isbank_example_gives_13_75_percent() -> None:
    # 10,000 TL loan, 12 x 888.49 TL, 50 TL fee deducted up front.
    rate = annual_cost_rate(
        net_disbursed=1_000_000 - 5_000, payments=[(m, 88_849) for m in range(1, 13)]
    )
    assert abs(rate - Decimal("0.1375")) < Decimal("0.00005")


def test_regulation_annex1_example_matches_the_official_rate() -> None:
    # Official Gazette 22.05.2015 No. 29363, Annex 1: "Effective interest rate (X) =
    # 16.48698695% a year" (translated). The example rounds each discounted payment to the kurus
    # before summing (its Note 1), so its X solves the rounded equation: at that X the unrounded
    # present value is 10,000.00997 TL.
    # We solve the unrounded equation and get 16.4872077%; both are 16.487% to three decimals.
    payments = [(m, 89_975) for m in range(1, 12)] + [(12, 89_981)]
    rate = annual_cost_rate(net_disbursed=1_000_000 - 5_000, payments=payments)
    assert abs(rate - Decimal("0.1648698695")) < Decimal("0.000005")
    assert abs(rate - Decimal("0.164872077")) < Decimal("0.000000001")


def test_fee_raises_the_rate_above_the_contract_rate() -> None:
    no_fee = annual_cost_rate(net_disbursed=1_000_000, payments=[(m, 88_849) for m in range(1, 13)])
    with_fee = annual_cost_rate(net_disbursed=995_000, payments=[(m, 88_849) for m in range(1, 13)])
    # 1% a month compounds to 12.68% a year.
    assert abs(no_fee - Decimal("0.126825")) < Decimal("0.00001")
    assert with_fee > no_fee


def test_payments_equal_to_the_amount_lent_give_zero() -> None:
    rate = annual_cost_rate(net_disbursed=120_000, payments=[(m, 10_000) for m in range(1, 13)])
    assert abs(rate) < Decimal("1e-12")


@pytest.mark.parametrize(
    ("net_disbursed", "payments"),
    [
        (0, [(1, 100)]),
        (-100, [(1, 100)]),
        (100, []),
        (100, [(0, 100)]),
        (100, [(2, 50), (1, 50)]),
        (100, [(1, 50), (1, 50)]),
        (100, [(1, -50)]),
    ],
)
def test_malformed_cash_flows_are_rejected(
    net_disbursed: int, payments: list[tuple[int, int]]
) -> None:
    with pytest.raises(ValueError):
        annual_cost_rate(net_disbursed=net_disbursed, payments=payments)
