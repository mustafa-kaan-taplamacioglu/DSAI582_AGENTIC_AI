"""rules.check: a compliant plan passes; each known-bad variant raises its own violation code,
and every violation names the rule it rests on (AS-3, AS-4 feedback signal 1)."""

from collections.abc import Callable
from decimal import Decimal
from pathlib import Path

import pytest

from medivade.compliance import check
from medivade.credit import assess, load_scorecard
from medivade.domain.credit import CreditEnvelope, FinancialProfile
from medivade.domain.financing import ProductType
from medivade.domain.pathway import Pathway, PathwayPhase
from medivade.domain.plan import Instalment, Plan, PlanSegment
from medivade.finance import amortisation_schedule
from medivade.rules import load_rules

REPO = Path(__file__).resolve().parents[2]
RULES = load_rules(REPO / "data" / "rules" / "financing.toml")
SCORECARD = load_scorecard(REPO / "data" / "credit" / "scorecard.toml")
LOAN_TAXES = (RULES.linked_loan.kkdf_rate.value, RULES.linked_loan.bsmv_rate.value)


def _phase(id: str, cost: int, depends_on: tuple[str, ...] = ()) -> PathwayPhase:
    return PathwayPhase(
        id=id,
        name_tr=id,
        depends_on=depends_on,
        duration_days=1,
        cost_kurus=cost,
        service_class="health_service",
    )


PATHWAY = Pathway(
    template_id="dental.implant_single",
    phases=(
        _phase("consult", 350_000),
        _phase("surgery", 3_500_000, ("consult",)),
        _phase("prosthetic", 2_500_000, ("surgery",)),
    ),
)
STARTS = {"consult": 0, "surgery": 7, "prosthetic": 98}
ENVELOPE = assess(
    True,
    FinancialProfile(
        monthly_net_income_kurus=6_000_000,
        monthly_debt_payments_kurus=600_000,
        bureau_score=1750,
        delinquencies_24m=0,
        credit_history_months=60,
        revolving_utilisation_pct=30,
    ),
    SCORECARD,
    RULES,
)


def segment(
    product: ProductType,
    phases: tuple[str, ...],
    principal: int,
    term: int,
    *,
    down: int = 0,
    rate_bp: int | None = None,
    first_due_day: int = 30,
) -> PlanSegment:
    rate = ENVELOPE.rates_bp[product] if rate_bp is None else rate_bp
    taxes = LOAN_TAXES if product is ProductType.LINKED_LOAN else ()
    rows = amortisation_schedule(principal, Decimal(rate) / 10_000, term, taxes)
    return PlanSegment(
        product=product,
        phase_ids=phases,
        principal_kurus=principal,
        down_payment_kurus=down,
        term_months=term,
        monthly_rate_bp=rate,
        instalments=tuple(
            Instalment(
                month=first_due_day // 30 + r.month - 1,
                due_day=first_due_day + 30 * (r.month - 1),
                amount_kurus=r.payment,
            )
            for r in rows
        ),
        provenance="plan.solve#test",
    )


def compliant() -> Plan:
    return Plan(
        template_id=PATHWAY.template_id,
        phase_starts=STARTS,
        segments=(
            segment(ProductType.ZERO_PCT, ("consult",), 350_000, 3),
            segment(ProductType.LINKED_LOAN, ("surgery",), 3_000_000, 24, down=500_000),
            segment(ProductType.CARD, ("prosthetic",), 2_500_000, 9),
        ),
    )


def with_segment(index: int, replacement: PlanSegment) -> Plan:
    plan = compliant()
    segments = list(plan.segments)
    segments[index] = replacement
    return plan.model_copy(update={"segments": tuple(segments)})


def test_a_compliant_plan_has_no_violations() -> None:
    assert check(compliant(), PATHWAY, ENVELOPE, RULES) == []


BIG_SURGERY = PATHWAY.model_copy(
    update={
        "phases": (
            PATHWAY.phases[0],
            _phase("surgery", 13_500_000, ("consult",)),
            PATHWAY.phases[2],
        )
    }
)

CASES: list[tuple[str, Callable[[], Plan], Pathway, CreditEnvelope]] = [
    (
        "PHASE_COVERAGE",
        lambda: compliant().model_copy(update={"segments": compliant().segments[:2]}),
        PATHWAY,
        ENVELOPE,
    ),
    (
        "AMOUNT_MISMATCH",
        lambda: with_segment(
            1, segment(ProductType.LINKED_LOAN, ("surgery",), 3_000_000, 24, down=400_000)
        ),
        PATHWAY,
        ENVELOPE,
    ),
    (
        "TERM_NOT_OFFERED",
        lambda: with_segment(0, segment(ProductType.ZERO_PCT, ("consult",), 350_000, 9)),
        PATHWAY,
        ENVELOPE,
    ),
    (
        "TERM_BAND_EXCEEDED",
        lambda: with_segment(
            1, segment(ProductType.LINKED_LOAN, ("surgery",), 13_000_000, 36, down=500_000)
        ),
        BIG_SURGERY,
        ENVELOPE,
    ),
    (
        "CARD_TERM_CAP",
        lambda: with_segment(2, segment(ProductType.CARD, ("prosthetic",), 2_500_000, 12)),
        PATHWAY,
        ENVELOPE,
    ),
    (
        "IN_HOUSE_TERM_CAP",
        lambda: with_segment(
            2, segment(ProductType.IN_HOUSE, ("prosthetic",), 2_500_000, 18, first_due_day=100)
        ),
        PATHWAY,
        ENVELOPE,
    ),
    (
        "ZERO_PCT_SUBSIDY_CAP",
        lambda: with_segment(
            1, segment(ProductType.ZERO_PCT, ("surgery",), 3_000_000, 6, down=500_000)
        ),
        PATHWAY,
        ENVELOPE,
    ),
    (
        "ENVELOPE_LIMIT",
        compliant,
        PATHWAY,
        ENVELOPE.model_copy(
            update={"limits_kurus": {**ENVELOPE.limits_kurus, ProductType.CARD: 1_000_000}}
        ),
    ),
    (
        "RATE_NOT_FROM_ENVELOPE",
        lambda: with_segment(
            1,
            segment(
                ProductType.LINKED_LOAN, ("surgery",), 3_000_000, 24, down=500_000, rate_bp=199
            ),
        ),
        PATHWAY,
        ENVELOPE,
    ),
    (
        "IN_HOUSE_BEFORE_PHASE",
        lambda: with_segment(
            2, segment(ProductType.IN_HOUSE, ("prosthetic",), 2_500_000, 12, first_due_day=30)
        ),
        PATHWAY,
        ENVELOPE,
    ),
    ("MONTHLY_CAP", compliant, PATHWAY, ENVELOPE.model_copy(update={"monthly_cap_kurus": 100_000})),
    (
        "NOT_ELIGIBLE",
        compliant,
        PATHWAY,
        ENVELOPE.model_copy(update={"eligible": False, "tier": None}),
    ),
]


@pytest.mark.parametrize(
    ("code", "make_plan", "pathway", "envelope"), CASES, ids=[c[0] for c in CASES]
)
def test_each_known_bad_plan_raises_its_code_with_a_rule(
    code: str, make_plan: Callable[[], Plan], pathway: Pathway, envelope: CreditEnvelope
) -> None:
    violations = check(make_plan(), pathway, envelope, RULES)
    assert code in [v.code for v in violations]
    assert all(v.rule and v.detail for v in violations)


def test_the_band_violation_cites_bddk_11152() -> None:
    plan = with_segment(
        1, segment(ProductType.LINKED_LOAN, ("surgery",), 13_000_000, 36, down=500_000)
    )
    [band] = [
        v for v in check(plan, BIG_SURGERY, ENVELOPE, RULES) if v.code == "TERM_BAND_EXCEEDED"
    ]
    assert "11152" in band.rule


def test_a_segment_needs_one_instalment_per_month() -> None:
    good = segment(ProductType.CARD, ("prosthetic",), 2_500_000, 9)
    with pytest.raises(ValueError, match="instalments"):
        PlanSegment.model_validate(good.model_dump() | {"term_months": 6})


# Fail-closed checks (security review of 5432410): a plan proposed by an LLM (P - solver) must
# not pass by omitting dates, misordering instalments or understating amounts.


def test_a_phase_without_a_start_date_is_a_violation() -> None:
    plan = compliant().model_copy(update={"phase_starts": {"consult": 0, "surgery": 7}})
    assert "PHASE_DATES" in [v.code for v in check(plan, PATHWAY, ENVELOPE, RULES)]


def test_a_phase_before_its_dependency_ends_is_a_violation() -> None:
    plan = compliant().model_copy(
        update={"phase_starts": {"consult": 0, "surgery": 0, "prosthetic": 98}}
    )
    assert "PHASE_ORDER" in [v.code for v in check(plan, PATHWAY, ENVELOPE, RULES)]


def test_understated_instalments_are_a_violation() -> None:
    honest = segment(ProductType.LINKED_LOAN, ("surgery",), 3_000_000, 24, down=500_000)
    halved = honest.model_copy(
        update={
            "instalments": tuple(
                i.model_copy(update={"amount_kurus": i.amount_kurus // 2})
                for i in honest.instalments
            )
        }
    )
    codes = [v.code for v in check(with_segment(1, halved), PATHWAY, ENVELOPE, RULES)]
    assert "INSTALMENT_MISMATCH" in codes


def test_instalments_out_of_month_order_are_rejected() -> None:
    good = segment(ProductType.CARD, ("prosthetic",), 2_500_000, 9)
    shuffled = (good.instalments[1], good.instalments[0], *good.instalments[2:])
    with pytest.raises(ValueError, match="consecutive"):
        PlanSegment.model_validate(good.model_dump() | {"instalments": shuffled})


def _paid_up_front(product: ProductType, phase: str, cost: int) -> PlanSegment:
    return PlanSegment(
        product=product,
        phase_ids=(phase,),
        principal_kurus=0,
        down_payment_kurus=cost,
        term_months=0,
        monthly_rate_bp=ENVELOPE.rates_bp[product],
        instalments=(),
        provenance="test",
    )


def test_a_phase_paid_in_full_up_front_has_no_term_and_complies() -> None:
    plan = with_segment(0, _paid_up_front(ProductType.IN_HOUSE, "consult", 350_000))
    assert check(plan, PATHWAY, ENVELOPE, RULES) == []


def test_up_front_still_has_to_pay_the_whole_phase() -> None:
    plan = with_segment(0, _paid_up_front(ProductType.IN_HOUSE, "consult", 300_000))
    assert [v.code for v in check(plan, PATHWAY, ENVELOPE, RULES)] == ["AMOUNT_MISMATCH"]


@pytest.mark.parametrize(
    "change",
    [{"principal_kurus": 100}, {"instalments": (Instalment(month=1, due_day=30, amount_kurus=1),)}],
)
def test_a_term_of_zero_carries_no_principal_and_no_instalments(
    change: dict[str, object],
) -> None:
    with pytest.raises(ValueError, match="up front"):
        PlanSegment.model_validate(
            _paid_up_front(ProductType.IN_HOUSE, "consult", 350_000).model_dump() | change
        )


def test_a_segment_with_no_principal_cannot_have_a_term() -> None:
    with pytest.raises(ValueError, match="up front"):
        segment(ProductType.IN_HOUSE, ("consult",), 0, 3, down=350_000)


def _shifted(base: PlanSegment, months: int) -> PlanSegment:
    return base.model_copy(
        update={
            "instalments": tuple(
                i.model_copy(update={"month": i.month + months, "due_day": i.due_day + 30 * months})
                for i in base.instalments
            )
        }
    )


def test_months_must_be_consecutive() -> None:
    late = _shifted(segment(ProductType.CARD, ("prosthetic",), 2_500_000, 9), 3)
    gap = (
        late.instalments[0],
        *(i.model_copy(update={"month": i.month + 1}) for i in late.instalments[1:]),
    )
    with pytest.raises(ValueError, match="consecutive"):
        PlanSegment.model_validate(late.model_dump() | {"instalments": gap})


# Fail-closed (security review of 023e895): once months could start anywhere, a plan could
# spread its segments over different months to slip under the monthly cap.


def test_a_loan_or_card_deferred_past_month_one_is_a_violation() -> None:
    late = _shifted(segment(ProductType.CARD, ("prosthetic",), 2_500_000, 9), 3)
    codes = [v.code for v in check(with_segment(2, late), PATHWAY, ENVELOPE, RULES)]
    assert codes == ["INSTALMENT_START"]


def test_in_house_instalments_start_with_their_phase_not_later() -> None:
    # The prosthetic starts on day 98, so the first in-house instalment is due in month 3 (day
    # 98 to 127 at the latest); month 4 is a deferral.
    on_time = segment(ProductType.IN_HOUSE, ("prosthetic",), 2_500_000, 12, first_due_day=100)
    assert check(with_segment(2, on_time), PATHWAY, ENVELOPE, RULES) == []
    deferred = _shifted(on_time, 1)
    codes = [v.code for v in check(with_segment(2, deferred), PATHWAY, ENVELOPE, RULES)]
    assert codes == ["INSTALMENT_START"]


def test_a_month_that_disagrees_with_its_due_day_is_a_violation() -> None:
    honest = segment(ProductType.CARD, ("prosthetic",), 2_500_000, 9)
    relabelled = honest.model_copy(
        update={
            "instalments": tuple(
                i.model_copy(update={"month": i.month + 6}) for i in honest.instalments
            )
        }
    )
    codes = [v.code for v in check(with_segment(2, relabelled), PATHWAY, ENVELOPE, RULES)]
    assert "INSTALMENT_DATES" in codes
