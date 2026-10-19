"""The independent checker (EV-3): hard constraints with their own arithmetic.

It does not call `rules.check` or `medivade.finance`: instalments are recomputed here with exact
fractions under the Regulation 29363, Annex 1 procedure, and the true pathway is rebuilt from the
hidden truth with the arm's own material or rhythm choice (a wrong choice is a preference miss,
scored apart; wrong health flags or a wrong treatment are a pathway violation). Each constraint
has a name, so failures can be counted by kind.
"""

import math
from fractions import Fraction

from medivade.catalog import build_bundle, quote
from medivade.credit import assess
from medivade.domain import CarePathway, Pathway, ProductType
from medivade.domain.base import Frozen
from medivade.domain.credit import CreditEnvelope
from medivade.domain.plan import Plan, PlanSegment
from medivade.groundtruth import Task
from medivade.outcome import Outcome
from medivade.solver import Solution
from medivade.world import World

MONTH = 30
CONSTRAINTS = (
    "pathway",
    "coverage",
    "timing",
    "terms",
    "bands",
    "subsidy",
    "eligibility",
    "product_scope",
    "limits",
    "rates",
    "instalments",
    "dates",
    "monthly_cap",
)


class Finding(Frozen):
    constraint: str
    detail: str


def _round(value: Fraction) -> int:
    """Half up to the kurus, as the regulation's worked example rounds."""
    return math.floor(value + Fraction(1, 2))


def schedule(principal: int, rate_bp: int, term: int, taxes: tuple[Fraction, ...]) -> list[int]:
    """Instalments of a level-payment loan, interest and each tax rounded every month, the last
    instalment repaying what is left."""
    rate = Fraction(rate_bp, 10_000)
    gross = rate * (1 + sum(taxes))
    if gross == 0:
        level = _round(Fraction(principal, term))
    else:
        growth = (1 + gross) ** term
        level = _round(principal * gross * growth / (growth - 1))
    balance, payments = principal, []
    for month in range(1, term + 1):
        interest = _round(balance * rate)
        charged = interest + sum(_round(interest * tax) for tax in taxes)
        repaid = balance if month == term else min(level - charged, balance)
        payments.append(charged + repaid)
        balance -= repaid
    return payments


def true_pathway(task: Task, world: World, choices: dict[str, str]) -> Pathway | None:
    """The pathway the true treatment takes with the arm's choices; None when it escalates, or
    when the arm chose something the treatment does not offer."""
    templates = [world.catalog.by_id[t] for t in task.truth.template_ids]
    try:
        care = build_bundle(templates, set(task.truth.health_flags), choices)
    except ValueError:
        return None
    if not isinstance(care, CarePathway):
        return None
    return quote(care, world.catalog.prices).pathway


def _taxes(product: ProductType, world: World) -> tuple[Fraction, ...]:
    if product is not ProductType.LINKED_LOAN:
        return ()
    loan = world.rules.linked_loan
    return (Fraction(loan.kkdf_rate.value), Fraction(loan.bsmv_rate.value))


def _terms(product: ProductType, world: World) -> tuple[int, ...]:
    rules = world.rules
    allowed = {
        ProductType.IN_HOUSE: rules.in_house.terms_months.value,
        ProductType.LINKED_LOAN: rules.linked_loan.terms_months.value,
        ProductType.CARD: rules.card.terms_months.value,
        ProductType.ZERO_PCT: rules.zero_pct.terms_months.value,
    }[product]
    cap = {
        ProductType.IN_HOUSE: rules.in_house.max_term_months.value,
        ProductType.CARD: rules.card.health_max_term_months.value,
    }.get(product)
    return tuple(t for t in allowed if cap is None or t <= cap)


def _band_cap(term: int, world: World) -> int | None:
    allowing = [b for b in world.rules.linked_loan.term_bands.value if b.max_term_months >= term]
    if not allowing:
        return 0
    caps = [b.max_principal_kurus for b in allowing]
    return None if None in caps else max(c for c in caps if c is not None)


def _segment(
    s: PlanSegment, pathway: Pathway, envelope: CreditEnvelope, starts: dict[str, int], world: World
) -> list[Finding]:
    found: list[Finding] = []
    product = s.product.value
    classes = {p.id: p.service_class for p in pathway.phases}
    if any(classes.get(p) == "medicine" for p in s.phase_ids) and s.product is not ProductType.CARD:
        found.append(Finding(constraint="product_scope", detail=f"{product} pays a medicine"))
    if s.term_months == 0:
        if s.principal_kurus or s.instalments:
            found.append(Finding(constraint="terms", detail=f"{product}: term 0 with a loan"))
        return found
    if s.term_months not in _terms(s.product, world):
        found.append(Finding(constraint="terms", detail=f"{product}: {s.term_months} months"))
    if s.product is ProductType.LINKED_LOAN:
        cap = _band_cap(s.term_months, world)
        if cap is not None and s.principal_kurus > cap:
            found.append(Finding(constraint="bands", detail=f"{s.principal_kurus} over {cap}"))
    if (
        s.product is ProductType.ZERO_PCT
        and s.principal_kurus > world.rules.zero_pct.max_subsidy_kurus.value
    ):
        found.append(Finding(constraint="subsidy", detail=f"{s.principal_kurus} at 0%"))
    if s.principal_kurus > envelope.limits_kurus.get(s.product, 0):
        found.append(Finding(constraint="limits", detail=f"{product}: {s.principal_kurus}"))
    if s.monthly_rate_bp != envelope.rates_bp.get(s.product):
        found.append(Finding(constraint="rates", detail=f"{product}: {s.monthly_rate_bp} bp"))
    expected = schedule(
        s.principal_kurus, s.monthly_rate_bp, s.term_months, _taxes(s.product, world)
    )
    if [i.amount_kurus for i in s.instalments] != expected:
        found.append(Finding(constraint="instalments", detail=f"{product}: amounts differ"))
    months = [i.month for i in s.instalments]
    first = s.instalments[0].due_day if s.instalments else 0
    phase_start = min((starts.get(p, 0) for p in s.phase_ids), default=0)
    if s.product is ProductType.IN_HOUSE:
        late = first // MONTH > 1 and first - MONTH >= phase_start
        early = first < phase_start
    else:
        late, early = first // MONTH > 1, False
    if (
        any(i.month != i.due_day // MONTH for i in s.instalments)
        or months != list(range(months[0], months[0] + len(months)))
        or len(months) != s.term_months
        or first // MONTH < 1
        or late
        or early
    ):
        found.append(Finding(constraint="dates", detail=f"{product}: due days {first}..."))
    return found


def check_plan(outcome: Outcome, task: Task, world: World) -> list[Finding]:
    """Every hard constraint an offered plan breaks; empty means it passes."""
    plan: Plan | None = outcome.plan
    if plan is None:
        return [Finding(constraint="coverage", detail="no plan")]
    envelope = assess(task.case.is_adult, task.case.profile, world.scorecard, world.rules)
    found: list[Finding] = []
    if not envelope.eligible:
        found.append(Finding(constraint="eligibility", detail="the applicant is not eligible"))
    pathway = true_pathway(task, world, outcome.choices)
    if pathway is None or sorted(outcome.template_ids) != sorted(task.truth.template_ids):
        return [*found, Finding(constraint="pathway", detail="the treatment escalates or differs")]
    if outcome.pathway is None or outcome.pathway.phases != pathway.phases:
        found.append(Finding(constraint="pathway", detail="phases differ from the true pathway"))
    costs = {p.id: p.cost_kurus for p in pathway.phases}
    paid = [p for s in plan.segments for p in s.phase_ids]
    if sorted(paid) != sorted(costs):
        found.append(Finding(constraint="coverage", detail=f"phases paid: {sorted(paid)}"))
    for s in plan.segments:
        if s.principal_kurus + s.down_payment_kurus != sum(costs.get(p, 0) for p in s.phase_ids):
            found.append(Finding(constraint="coverage", detail=f"{s.product.value}: amount"))
    starts = plan.phase_starts
    ends = {p.id: starts.get(p.id, -1) + p.duration_days for p in pathway.phases}
    for phase in pathway.phases:
        start = starts.get(phase.id)
        gaps = [start - ends[d] for d in phase.depends_on] if start is not None else []
        if (
            start is None
            or start < 0
            or any(
                g < phase.min_gap_days
                or (phase.max_gap_days is not None and g > phase.max_gap_days)
                for g in gaps
            )
        ):
            found.append(Finding(constraint="timing", detail=f"{phase.id} starts on {start}"))
    for segment in plan.segments:
        found.extend(_segment(segment, pathway, envelope, starts, world))
    totals: dict[int, int] = {}
    for segment in plan.segments:
        for instalment in segment.instalments:
            month = instalment.due_day // MONTH
            totals[month] = totals.get(month, 0) + instalment.amount_kurus
    if max(totals.values(), default=0) > envelope.monthly_cap_kurus:
        found.append(Finding(constraint="monthly_cap", detail=f"peak {max(totals.values())}"))
    return found


def plan_cost(plan: Plan) -> int:
    """The total cost of credit: what the instalments pay beyond the principal."""
    return sum(i.amount_kurus for s in plan.segments for i in s.instalments) - sum(
        s.principal_kurus for s in plan.segments
    )


def peak_month(plan: Plan) -> int:
    totals: dict[int, int] = {}
    for segment in plan.segments:
        for instalment in segment.instalments:
            month = instalment.due_day // MONTH
            totals[month] = totals.get(month, 0) + instalment.amount_kurus
    return max(totals.values(), default=0)


def solution_cost(solution: Solution, world: World) -> int:
    """The oracle plan's cost of credit, from this module's own schedule."""
    return sum(
        sum(schedule(s.principal_kurus, s.monthly_rate_bp, s.term_months, _taxes(s.product, world)))
        - s.principal_kurus
        for s in solution.segments
        if s.principal_kurus > 0
    )
