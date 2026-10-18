"""From a choice of dates and segments to a dated payment plan, and from a plan to the patient's
offer.

`to_plan` turns what `plan.solve` chose (spec v2 §2.4), or what P - solver's Planner proposed,
into a plan. Each financed segment gets the
instalments of `finance.amortisation_schedule`, falling on the patient's due day each month.
Months are 30 days and day 0 is the 1st of month 0, so day d of month m is offset 30m + d - 1.
Instalments start in month 1, except that a clinic's own instalments start no earlier than the
first phase they pay for (the IN_HOUSE_BEFORE_PHASE rule). A segment the down payment covers
in full is paid up front: a term of 0 and no instalments.
"""

import math
from decimal import Decimal

from medivade.domain import FinancingOption, Pathway, ProductType
from medivade.domain.plan import DAYS_PER_MONTH, Instalment, Plan, PlanSegment
from medivade.finance import amortisation_schedule
from medivade.patient import Offer
from medivade.solver import SegmentChoice


def due_day(month: int, day_of_month: int) -> int:
    return DAYS_PER_MONTH * month + day_of_month - 1


def to_plan(
    phase_starts: dict[str, int],
    choices: tuple[SegmentChoice, ...],
    pathway: Pathway,
    options: tuple[FinancingOption, ...],
    *,
    due_day_of_month: int,
    provenance: str,
) -> Plan:
    taxes = {option.product: option.taxes_on_interest for option in options}
    segments: list[PlanSegment] = []
    for choice in choices:
        instalments: tuple[Instalment, ...] = ()
        term = choice.term_months
        if choice.principal_kurus == 0:
            term = 0
        else:
            first = 1
            if choice.product is ProductType.IN_HOUSE:
                start = min(phase_starts[p] for p in choice.phase_ids)
                first = max(1, math.ceil((start - due_day_of_month + 1) / DAYS_PER_MONTH))
            rows = amortisation_schedule(
                choice.principal_kurus,
                Decimal(choice.monthly_rate_bp) / 10_000,
                term,
                taxes[choice.product],
            )
            instalments = tuple(
                Instalment(
                    month=first + row.month - 1,
                    due_day=due_day(first + row.month - 1, due_day_of_month),
                    amount_kurus=row.payment,
                )
                for row in rows
            )
        segments.append(
            PlanSegment(
                product=choice.product,
                phase_ids=choice.phase_ids,
                principal_kurus=choice.principal_kurus,
                down_payment_kurus=choice.down_payment_kurus,
                term_months=term,
                monthly_rate_bp=choice.monthly_rate_bp,
                instalments=instalments,
                provenance=provenance,
            )
        )
    return Plan(
        template_id=pathway.template_id,
        phase_starts=phase_starts,
        segments=tuple(segments),
    )


def offer_of(
    plan: Plan, pathway: Pathway, template_ids: tuple[str, ...], choices: dict[str, str]
) -> Offer:
    """What the patient weighs: the real peak month, the down payment, what each product
    finances, and the day the last phase ends."""
    financed: dict[ProductType, int] = {}
    for segment in plan.segments:
        paid = segment.principal_kurus + segment.down_payment_kurus
        financed[segment.product] = financed.get(segment.product, 0) + paid
    durations = {phase.id: phase.duration_days for phase in pathway.phases}
    return Offer(
        template_ids=template_ids,
        choices=choices,
        peak_monthly_kurus=plan.peak_monthly_kurus,
        down_payment_kurus=sum(s.down_payment_kurus for s in plan.segments),
        financed_by_product=financed,
        last_day=max(start + durations[p] for p, start in plan.phase_starts.items()),
    )
