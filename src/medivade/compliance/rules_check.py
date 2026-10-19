"""`rules.check`: the Compliance agent's tool (spec v2 §2.4 and §2.5).

It checks a plan against the financing rules and the credit envelope. It returns violation
codes, each naming the rule it rests on, so the Planner can revise. This is the first feedback
signal of the loop. The independent evaluation checker (EV-3) is separate code.
"""

from decimal import Decimal

from medivade.domain.base import Frozen
from medivade.domain.credit import CreditEnvelope
from medivade.domain.financing import ProductType
from medivade.domain.pathway import Pathway
from medivade.domain.plan import DAYS_PER_MONTH, Plan, PlanSegment
from medivade.finance import amortisation_schedule
from medivade.rules import FinancingRules, citations

IN_HOUSE_TIMING_RULE = (
    "design: a clinic's own instalments fall due only once the care they pay for has started"
)


PHASE_TIMING_RULE = "the treatment pathway: phase order and minimum and maximum gaps"
INSTALMENT_START_RULE = (
    "design: no product offers a grace period; instalments start in month 1, and a clinic's own "
    "instalments in the first month whose due day falls on or after the care they pay for starts"
)
INSTALMENT_DATES_RULE = "design: an instalment's month is the 30-day month of its due day"
ARITHMETIC_RULE = (
    "Regulation 29363, Annex 1 annuity arithmetic, as computed by finance.amortisation_schedule"
)


class Violation(Frozen):
    code: str
    rule: str
    """Where the rule comes from: a law and article, or a design rationale."""
    detail: str


def _rule(rules: FinancingRules, path: str) -> str:
    cite = citations(rules)[path]
    if cite.kind == "legal":
        return f"{cite.law}, {cite.article}"
    return f"design ({cite.decided_by}, {cite.decided_on}): {cite.rationale}"


def _terms(rules: FinancingRules, product: ProductType) -> tuple[int, ...]:
    return {
        ProductType.IN_HOUSE: rules.in_house.terms_months.value,
        ProductType.LINKED_LOAN: rules.linked_loan.terms_months.value,
        ProductType.CARD: rules.card.terms_months.value,
        ProductType.ZERO_PCT: rules.zero_pct.terms_months.value,
    }[product]


def _band_cap(rules: FinancingRules, term: int) -> int | None:
    allowing = [b for b in rules.linked_loan.term_bands.value if b.max_term_months >= term]
    if not allowing or any(b.max_principal_kurus is None for b in allowing):
        return None if allowing else 0
    return max(b.max_principal_kurus for b in allowing if b.max_principal_kurus is not None)


def _taxes(product: ProductType, rules: FinancingRules) -> tuple[Decimal, ...]:
    if product is ProductType.LINKED_LOAN:
        return (rules.linked_loan.kkdf_rate.value, rules.linked_loan.bsmv_rate.value)
    return ()


def _phase_timing(plan: Plan, pathway: Pathway) -> list[Violation]:
    ids = {p.id for p in pathway.phases}
    missing = sorted(ids - set(plan.phase_starts))
    extra = sorted(set(plan.phase_starts) - ids)
    found: list[Violation] = []
    if missing or extra:
        found.append(
            Violation(
                code="PHASE_DATES",
                rule=PHASE_TIMING_RULE,
                detail=f"no start date for {missing}; unknown phases {extra}",
            )
        )
    by_id = {p.id: p for p in pathway.phases}
    for phase in pathway.phases:
        start = plan.phase_starts.get(phase.id)
        if start is None:
            continue
        if start < 0:
            found.append(
                Violation(
                    code="PHASE_ORDER",
                    rule=PHASE_TIMING_RULE,
                    detail=f"{phase.id} starts on day {start}",
                )
            )
        for dependency in phase.depends_on:
            before = plan.phase_starts.get(dependency)
            if before is None:
                continue
            gap = start - (before + by_id[dependency].duration_days)
            too_late = phase.max_gap_days is not None and gap > phase.max_gap_days
            if gap < phase.min_gap_days or too_late:
                found.append(
                    Violation(
                        code="PHASE_ORDER",
                        rule=PHASE_TIMING_RULE,
                        detail=f"{phase.id} starts {gap} days after {dependency} ends; "
                        f"allowed {phase.min_gap_days}..{phase.max_gap_days}",
                    )
                )
    return found


def _segment_rules(
    segment: PlanSegment, envelope: CreditEnvelope, rules: FinancingRules
) -> list[Violation]:
    found: list[Violation] = []
    product, term, principal = segment.product, segment.term_months, segment.principal_kurus
    terms_path = f"{product.value}.terms_months"
    if term not in _terms(rules, product):
        found.append(
            Violation(
                code="TERM_NOT_OFFERED",
                rule=_rule(rules, terms_path),
                detail=f"{product.value}: {term} months",
            )
        )
    if product is ProductType.LINKED_LOAN:
        cap = _band_cap(rules, term)
        if cap is not None and principal > cap:
            found.append(
                Violation(
                    code="TERM_BAND_EXCEEDED",
                    rule=_rule(rules, "linked_loan.term_bands"),
                    detail=f"{principal} kurus over {term} months; the band allows {cap}",
                )
            )
    if product is ProductType.CARD and term > rules.card.health_max_term_months.value:
        found.append(
            Violation(
                code="CARD_TERM_CAP",
                rule=_rule(rules, "card.health_max_term_months"),
                detail=f"{term} > {rules.card.health_max_term_months.value} months",
            )
        )
    if product is ProductType.IN_HOUSE and term > rules.in_house.max_term_months.value:
        found.append(
            Violation(
                code="IN_HOUSE_TERM_CAP",
                rule=_rule(rules, "in_house.max_term_months"),
                detail=f"{term} > {rules.in_house.max_term_months.value} months",
            )
        )
    if product is ProductType.ZERO_PCT and principal > rules.zero_pct.max_subsidy_kurus.value:
        found.append(
            Violation(
                code="ZERO_PCT_SUBSIDY_CAP",
                rule=_rule(rules, "zero_pct.max_subsidy_kurus"),
                detail=f"{principal} > {rules.zero_pct.max_subsidy_kurus.value} kurus",
            )
        )
    limit = envelope.limits_kurus.get(product, 0)
    if principal > limit:
        found.append(
            Violation(
                code="ENVELOPE_LIMIT",
                rule="credit envelope (credit.assess)",
                detail=f"{product.value}: {principal} > {limit} kurus",
            )
        )
    expected = amortisation_schedule(
        principal, Decimal(segment.monthly_rate_bp) / 10_000, term, _taxes(product, rules)
    )
    wrong = [
        i.month
        for i, row in zip(segment.instalments, expected, strict=True)
        if i.amount_kurus != row.payment
    ]
    if wrong:
        found.append(
            Violation(
                code="INSTALMENT_MISMATCH",
                rule=ARITHMETIC_RULE,
                detail=f"{product.value}: instalments in months {wrong} differ from the schedule",
            )
        )
    rate = envelope.rates_bp.get(product)
    if rate is None or segment.monthly_rate_bp != rate:
        found.append(
            Violation(
                code="RATE_NOT_FROM_ENVELOPE",
                rule="credit envelope (credit.assess)",
                detail=f"{product.value}: {segment.monthly_rate_bp} bp, envelope {rate} bp",
            )
        )
    return found


def _instalment_dates(segment: PlanSegment, starts: list[int]) -> list[Violation]:
    """Fail closed on dates: a plan that spreads its segments over later months would otherwise
    slip under the monthly cap, which is checked per month."""
    found: list[Violation] = []
    relabelled = [i.month for i in segment.instalments if i.month != i.due_day // DAYS_PER_MONTH]
    if relabelled:
        found.append(
            Violation(
                code="INSTALMENT_DATES",
                rule=INSTALMENT_DATES_RULE,
                detail=f"{segment.product.value}: months {relabelled} disagree with their due days",
            )
        )
    first = segment.instalments[0].due_day
    month = first // DAYS_PER_MONTH
    if segment.product is ProductType.IN_HOUSE and starts:
        late = month > 1 and first - DAYS_PER_MONTH >= min(starts)
    else:
        late = month > 1
    if month < 1 or late:
        found.append(
            Violation(
                code="INSTALMENT_START",
                rule=INSTALMENT_START_RULE,
                detail=f"{segment.product.value}: first due on day {first}, month {month}",
            )
        )
    return found


def check(
    plan: Plan, pathway: Pathway, envelope: CreditEnvelope, rules: FinancingRules
) -> list[Violation]:
    """Every rule the plan breaks; an empty list means the plan complies."""
    if not envelope.eligible:
        return [
            Violation(
                code="NOT_ELIGIBLE",
                rule="credit envelope (credit.assess)",
                detail="no plan may be offered after a decline",
            )
        ]
    found = _phase_timing(plan, pathway)
    costs = {p.id: p.cost_kurus for p in pathway.phases}
    paid = [pid for s in plan.segments for pid in s.phase_ids]
    missing = sorted(set(costs) - set(paid))
    doubled = sorted({pid for pid in paid if paid.count(pid) > 1})
    unknown = sorted(set(paid) - set(costs))
    if missing or doubled or unknown:
        found.append(
            Violation(
                code="PHASE_COVERAGE",
                rule="every phase paid exactly once",
                detail=f"missing {missing}, paid twice {doubled}, unknown {unknown}",
            )
        )
    for segment in plan.segments:
        financed = sum(costs.get(pid, 0) for pid in segment.phase_ids)
        if segment.principal_kurus + segment.down_payment_kurus != financed:
            found.append(
                Violation(
                    code="AMOUNT_MISMATCH",
                    rule="principal + down payment = cost of the phases paid",
                    detail=(
                        f"{segment.product.value}: {segment.principal_kurus} + "
                        f"{segment.down_payment_kurus} != {financed}"
                    ),
                )
            )
        if segment.term_months == 0:
            continue
        found.extend(_segment_rules(segment, envelope, rules))
        starts = [plan.phase_starts[pid] for pid in segment.phase_ids if pid in plan.phase_starts]
        found.extend(_instalment_dates(segment, starts))
        if (
            segment.product is ProductType.IN_HOUSE
            and starts
            and min(i.due_day for i in segment.instalments) < min(starts)
        ):
            found.append(
                Violation(
                    code="IN_HOUSE_BEFORE_PHASE",
                    rule=IN_HOUSE_TIMING_RULE,
                    detail=f"first instalment on day {segment.instalments[0].due_day}, "
                    f"phase starts on day {min(starts)}",
                )
            )
    if plan.peak_monthly_kurus > envelope.monthly_cap_kurus:
        found.append(
            Violation(
                code="MONTHLY_CAP",
                rule="credit envelope (credit.assess)",
                detail=f"peak {plan.peak_monthly_kurus} > cap {envelope.monthly_cap_kurus} kurus",
            )
        )
    return found
