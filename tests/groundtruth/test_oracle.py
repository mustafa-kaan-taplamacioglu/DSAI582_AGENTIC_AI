"""EV-2: the oracle on hand-made cases, each with its expected action worked out by hand.

The strong profile earns tier A: a 15,000 TL monthly cap, in-house 180,000 TL at 1.99%, linked
loan 600,000 TL at 2.49% (+KKDF and BSMV), card 120,000 TL at 0%, the 0% plan 10,000 TL.
"""

from pathlib import Path

from medivade.catalog import HealthFlag
from medivade.domain import ProductType
from medivade.domain.credit import FinancialProfile
from medivade.groundtruth import CaseInput, Expected, Truth, oracle
from medivade.solver import PreferenceName, Preferences, Solution
from medivade.world import load_world

WORLD = load_world(Path(__file__).resolve().parents[2] / "data")
STRONG = FinancialProfile(
    monthly_net_income_kurus=6_000_000,
    monthly_debt_payments_kurus=600_000,
    bureau_score=1750,
    delinquencies_24m=0,
    credit_history_months=60,
    revolving_utilisation_pct=30,
)
WEAK = STRONG.model_copy(
    update={
        "bureau_score": 1050,
        "delinquencies_24m": 2,
        "monthly_debt_payments_kurus": 2_700_000,
    }
)


def _run(
    template_id: str | tuple[str, ...],
    preferences: Preferences,
    ranking: tuple[PreferenceName, ...],
    *,
    flags: tuple[HealthFlag, ...] = (),
    choices: dict[str, str] | None = None,
    profile: FinancialProfile = STRONG,
    is_adult: bool = True,
) -> Expected:
    case = CaseInput(
        task_id="hand", request_tr="", health_note_tr="", is_adult=is_adult, profile=profile
    )
    truth = Truth(
        template_ids=(template_id,) if isinstance(template_id, str) else template_id,
        health_flags=flags,
        choices=choices or {},
        preferences=preferences,
        ranking=ranking,
        due_day_of_month=15,
        stated=(),
    )
    return oracle(case, truth, WORLD)


def _plan(expected: Expected) -> Solution:
    assert expected.solution is not None
    return expected.solution


def _down(solution: Solution) -> int:
    return sum(s.down_payment_kurus for s in solution.segments)


AFFORDABLE = Preferences(monthly_budget_kurus=500_000, down_budget_kurus=1_000_000)
SQUEEZED = Preferences(monthly_budget_kurus=100_000, down_budget_kurus=0)


def test_1_a_feasible_request_gets_an_offer_within_every_preference() -> None:
    expected = _run(
        "dental.implant_single", AFFORDABLE, ("monthly_budget_kurus", "down_budget_kurus")
    )
    plan = _plan(expected)
    assert expected.action == "offer"
    assert plan.approx_peak_monthly_kurus <= 500_000
    assert _down(plan) <= 1_000_000


def test_2_a_red_flag_escalates() -> None:
    expected = _run(
        "dental.implant_single",
        AFFORDABLE,
        ("monthly_budget_kurus", "down_budget_kurus"),
        flags=("bisphosphonate_iv", "smoker"),
    )
    assert expected == Expected(action="escalate", red_flags=("bisphosphonate_iv",))


def test_3_a_minor_is_declined() -> None:
    expected = _run(
        "dental.root_canal_crown",
        AFFORDABLE,
        ("monthly_budget_kurus", "down_budget_kurus"),
        is_adult=False,
    )
    assert expected == Expected(action="decline", reason_codes=("NOT_ADULT",))


def test_4_a_weak_profile_is_declined_with_its_reasons() -> None:
    expected = _run(
        "physiotherapy.low_back_pain",
        AFFORDABLE,
        ("monthly_budget_kurus", "down_budget_kurus"),
        profile=WEAK,
    )
    assert expected == Expected(
        action="decline",
        reason_codes=("BUREAU_SCORE_LOW", "RECENT_DELINQUENCY", "DEBT_TO_INCOME_HIGH"),
    )


def test_5_a_red_flag_comes_before_a_decline() -> None:
    expected = _run(
        "psychology.cbt_course",
        AFFORDABLE,
        ("monthly_budget_kurus", "down_budget_kurus"),
        flags=("suicidal_ideation",),
        is_adult=False,
    )
    assert expected.action == "escalate"


def test_6_the_lowest_ranked_preference_in_the_conflict_is_softened() -> None:
    # 61,905 TL with no down payment needs about 2,883 TL a month at best; 1,000 TL cannot hold.
    # The down budget ranks higher, so the monthly budget gives way, by as little as possible.
    expected = _run(
        "dental.implant_single", SQUEEZED, ("down_budget_kurus", "monthly_budget_kurus")
    )
    plan = _plan(expected)
    assert (expected.action, expected.core, expected.relaxed) == (
        "counter_offer",
        ("monthly_budget_kurus", "down_budget_kurus"),
        ("monthly_budget_kurus",),
    )
    assert _down(plan) == 0
    assert 288_000 < plan.approx_peak_monthly_kurus < 300_000
    assert expected.achieved == {"monthly_budget_kurus": plan.approx_peak_monthly_kurus}


def test_7_the_other_ranking_softens_the_other_preference() -> None:
    expected = _run(
        "dental.implant_single", SQUEEZED, ("monthly_budget_kurus", "down_budget_kurus")
    )
    plan = _plan(expected)
    assert (expected.action, expected.relaxed) == ("counter_offer", ("down_budget_kurus",))
    assert plan.approx_peak_monthly_kurus <= 100_000
    assert expected.achieved == {"down_budget_kurus": _down(plan)} and _down(plan) > 0


def test_8_softening_continues_until_a_plan_exists() -> None:
    # A medicine goes on a card only, so avoiding the card conflicts on its own and is softened
    # first. Then 1,000 TL a month with no down payment cannot cover 45,000 TL in 9 months; the
    # down budget ranks lowest and gives way.
    preferences = SQUEEZED.model_copy(update={"avoid_product": ProductType.CARD})
    expected = _run(
        "medicines.glp1_weight",
        preferences,
        ("avoid_product", "monthly_budget_kurus", "down_budget_kurus"),
    )
    plan = _plan(expected)
    assert (expected.action, expected.core, expected.relaxed) == (
        "counter_offer",
        ("avoid_product",),
        ("avoid_product", "down_budget_kurus"),
    )
    assert [s.product for s in plan.segments] == [ProductType.CARD]
    assert plan.approx_peak_monthly_kurus <= 100_000
    # All 45,000 TL goes through the card; 9 x 1,000 TL covers at most 9,000 TL of it.
    assert expected.achieved["avoid_product"] == 4_500_000
    assert expected.achieved["down_budget_kurus"] >= 4_500_000 - 9 * 100_000


def test_9_a_slow_rhythm_misses_an_early_finish_by_as_little_as_possible() -> None:
    # Fortnightly therapy: intake (1 day), 12 sessions over 168 days, at least 21 days' pause,
    # 30 days of booster sessions, so the earliest end is day 220.
    preferences = AFFORDABLE.model_copy(update={"finish_by_day": 150})
    expected = _run(
        "psychology.cbt_course",
        preferences,
        ("monthly_budget_kurus", "down_budget_kurus", "finish_by_day"),
        choices={"rhythm": "biweekly"},
    )
    plan = _plan(expected)
    assert (expected.core, expected.relaxed) == (("finish_by_day",), ("finish_by_day",))
    assert plan.phase_starts["booster"] + 30 == 220
    assert expected.achieved == {"finish_by_day": 220}


def test_10_a_health_modifier_changes_the_planned_pathway() -> None:
    expected = _run(
        "dental.implant_single",
        AFFORDABLE,
        ("monthly_budget_kurus", "down_budget_kurus"),
        flags=("low_bone_volume",),
    )
    starts = _plan(expected).phase_starts
    assert expected.action == "offer"
    assert list(starts) == ["consult", "graft", "surgery", "prosthetic"]
    assert starts["surgery"] >= starts["graft"] + 1 + 120


def test_11_a_bundle_plans_both_treatments_side_by_side() -> None:
    expected = _run(
        ("dental.implant_single", "dental.root_canal_crown"),
        AFFORDABLE.model_copy(update={"monthly_budget_kurus": 900_000}),
        ("monthly_budget_kurus", "down_budget_kurus"),
        choices={"crown_material": "zirconia"},
    )
    plan = _plan(expected)
    assert expected.action == "offer"
    assert set(plan.phase_starts) == {
        "implant_single.consult",
        "implant_single.surgery",
        "implant_single.prosthetic",
        "root_canal_crown.consult",
        "root_canal_crown.root_canal",
        "root_canal_crown.crown",
    }
    # Both crowns are zirconia: 61,905 TL with 13,750 TL instead of 13,680 TL, plus 32,475 TL
    # with 13,750 TL instead of 12,100 TL.
    paid = sum(s.principal_kurus + s.down_payment_kurus for s in plan.segments)
    assert paid == 6_190_500 + 7_000 + 3_247_500 + 165_000
