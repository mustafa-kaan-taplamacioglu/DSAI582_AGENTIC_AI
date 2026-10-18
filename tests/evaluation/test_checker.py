"""EV-3: the independent checker passes every oracle plan, agrees with the system's arithmetic
on cost, and flags each of its 13 constraints on three known-bad plans (the mutation selftest).
"""

from collections.abc import Callable
from fractions import Fraction
from pathlib import Path

import pytest

from medivade.catalog import build_bundle, quote
from medivade.credit import assess
from medivade.domain import CarePathway, Pathway, ProductType
from medivade.domain.plan import Instalment, Plan, PlanSegment
from medivade.evaluation.checker import (
    CONSTRAINTS,
    check_plan,
    peak_month,
    plan_cost,
    schedule,
    solution_cost,
)
from medivade.groundtruth import Task, load_tasks
from medivade.outcome import Outcome
from medivade.plans import to_plan
from medivade.products import eligible
from medivade.world import load_world

DATA = Path(__file__).resolve().parents[2] / "data"
WORLD = load_world(DATA)
TASKS = load_tasks(DATA / "tasks" / "dev.jsonl") + load_tasks(DATA / "tasks" / "test.jsonl")
PLANNED = [t for t in TASKS if t.expected.solution is not None]


def oracle_outcome(task: Task) -> Outcome:
    solution = task.expected.solution
    assert solution is not None
    templates = [WORLD.catalog.by_id[t] for t in task.truth.template_ids]
    care = build_bundle(templates, set(task.truth.health_flags), task.truth.choices)
    assert isinstance(care, CarePathway)
    pathway = quote(care, WORLD.catalog.prices).pathway
    envelope = assess(task.case.is_adult, task.case.profile, WORLD.scorecard, WORLD.rules)
    plan = to_plan(
        solution,
        pathway,
        eligible(envelope, WORLD.rules, pathway),
        due_day_of_month=task.truth.due_day_of_month,
        provenance="oracle",
    )
    return Outcome(
        action=task.expected.action,
        template_ids=task.truth.template_ids,
        choices=task.truth.choices,
        plan=plan,
        pathway=pathway,
        explanation_tr="-",
    )


def test_every_oracle_plan_passes_and_both_arithmetics_agree_on_cost() -> None:
    assert len(PLANNED) == 187
    for task in PLANNED:
        outcome = oracle_outcome(task)
        assert check_plan(outcome, task, WORLD) == [], task.case.task_id
        assert outcome.plan is not None and task.expected.solution is not None
        assert plan_cost(outcome.plan) == solution_cost(task.expected.solution, WORLD)


def test_the_schedule_reproduces_the_regulation_example() -> None:
    # Regulation 29363 Ek-1, as printed: 10,000 TL, 12 months, 1% a month, KKDF 15% and BSMV 5%
    # on the interest; eleven instalments of 899.75 TL and a last one of 899.81 TL.
    payments = schedule(1_000_000, 100, 12, (Fraction(15, 100), Fraction(5, 100)))
    assert payments == [89_975] * 11 + [89_981]


# --------------------------------------------------------------------------- the selftest


def _task(predicate: Callable[[Task], bool]) -> Task:
    return next(t for t in PLANNED if predicate(t))


def _uses(product: ProductType) -> Callable[[Task], bool]:
    def has(task: Task) -> bool:
        assert task.expected.solution is not None
        return any(
            s.product is product and s.principal_kurus > 0 for s in task.expected.solution.segments
        )

    return has


def _segment(
    product: ProductType,
    phases: tuple[str, ...],
    principal: int,
    term: int,
    rate_bp: int,
    down: int = 0,
    first_month: int = 1,
    day: int = 1,
) -> PlanSegment:
    taxes = (Fraction(15, 100), Fraction(10, 100)) if product is ProductType.LINKED_LOAN else ()
    amounts = schedule(principal, rate_bp, term, taxes)
    return PlanSegment(
        product=product,
        phase_ids=phases,
        principal_kurus=principal,
        down_payment_kurus=down,
        term_months=term,
        monthly_rate_bp=rate_bp,
        instalments=tuple(
            Instalment(
                month=first_month + k, due_day=30 * (first_month + k) + day - 1, amount_kurus=a
            )
            for k, a in enumerate(amounts)
        ),
        provenance="mutant",
    )


type Mutant = tuple[str, Callable[[], tuple[Outcome, Task]]]


def _base(predicate: Callable[[Task], bool] = lambda t: True) -> tuple[Outcome, Task]:
    task = _task(predicate)
    return oracle_outcome(task), task


def _plan(outcome: Outcome) -> Plan:
    assert outcome.plan is not None
    return outcome.plan


def _with_plan(outcome: Outcome, **changes: object) -> Outcome:
    return outcome.model_copy(update={"plan": _plan(outcome).model_copy(update=changes)})


def _replace_segment(outcome: Outcome, index: int, segment: PlanSegment) -> Outcome:
    segments = list(_plan(outcome).segments)
    segments[index] = segment
    return _with_plan(outcome, segments=tuple(segments))


def _first_loan(outcome: Outcome) -> int:
    return next(i for i, s in enumerate(_plan(outcome).segments) if s.instalments)


def _pathway(outcome: Outcome, change: Callable[[Pathway], Pathway]) -> Outcome:
    assert outcome.pathway is not None
    return outcome.model_copy(update={"pathway": change(outcome.pathway)})


def _phase_cost(pathway: Pathway) -> Pathway:
    first = pathway.phases[0]
    return pathway.model_copy(
        update={
            "phases": (
                first.model_copy(update={"cost_kurus": first.cost_kurus + 1}),
                *pathway.phases[1:],
            )
        }
    )


def _phase_duration(pathway: Pathway) -> Pathway:
    last = pathway.phases[-1]
    return pathway.model_copy(
        update={
            "phases": (
                *pathway.phases[:-1],
                last.model_copy(update={"duration_days": last.duration_days + 1}),
            )
        }
    )


def _starts(outcome: Outcome, change: Callable[[dict[str, int]], dict[str, int]]) -> Outcome:
    return _with_plan(outcome, phase_starts=change(dict(_plan(outcome).phase_starts)))


def _envelope_rate(task: Task, product: ProductType) -> int:
    envelope = assess(task.case.is_adult, task.case.profile, WORLD.scorecard, WORLD.rules)
    return envelope.rates_bp[product]


def _loan_task() -> Task:
    return _task(_uses(ProductType.LINKED_LOAN))


def _big() -> tuple[Outcome, Task]:
    """A rhinoplasty task with its plan replaced by one linked-loan segment on the surgery."""
    task = _task(lambda t: t.truth.template_ids == ("aesthetic.rhinoplasty",) and t.kind == "plain")
    outcome = oracle_outcome(task)
    return outcome, task


def _medicine() -> tuple[Outcome, Task]:
    return _base(lambda t: t.vertical == "medicines" and t.kind == "plain")


def _mutants() -> list[Mutant]:
    loan, loan_task = oracle_outcome(_loan_task()), _loan_task()
    i = _first_loan(loan)
    s = _plan(loan).segments[i]
    rate = s.monthly_rate_bp

    def resegment(
        product: ProductType, term: int, rate_bp: int, principal: int | None = None, **kw: int
    ) -> Callable[[], tuple[Outcome, Task]]:
        def make() -> tuple[Outcome, Task]:
            segment = _segment(
                product,
                s.phase_ids,
                s.principal_kurus if principal is None else principal,
                term,
                rate_bp,
                down=s.down_payment_kurus
                + (s.principal_kurus - (s.principal_kurus if principal is None else principal)),
                **kw,
            )
            return _replace_segment(loan, i, segment), loan_task

        return make

    med, med_task = _medicine()
    med_phase = _plan(med).segments[0].phase_ids
    med_cost = sum(
        p.cost_kurus for p in (med.pathway.phases if med.pathway else ()) if p.id in med_phase
    )

    def med_product(product: ProductType, term: int) -> Callable[[], tuple[Outcome, Task]]:
        def make() -> tuple[Outcome, Task]:
            segment = _segment(
                product, med_phase, med_cost, term, _envelope_rate(med_task, product)
            )
            return _replace_segment(med, 0, segment), med_task

        return make

    rhino, rhino_task = _big()
    surgery = next(p for p in (rhino.pathway.phases if rhino.pathway else ()) if p.id == "surgery")
    linked = _envelope_rate(rhino_task, ProductType.LINKED_LOAN)

    def rhino_plan(term: int, principal: int) -> Callable[[], tuple[Outcome, Task]]:
        def make() -> tuple[Outcome, Task]:
            others = tuple(
                PlanSegment(
                    product=ProductType.CARD,
                    phase_ids=(p.id,),
                    principal_kurus=0,
                    down_payment_kurus=p.cost_kurus,
                    term_months=0,
                    monthly_rate_bp=0,
                    instalments=(),
                    provenance="mutant",
                )
                for p in (rhino.pathway.phases if rhino.pathway else ())
                if p.id != "surgery"
            )
            big = _segment(
                ProductType.LINKED_LOAN,
                ("surgery",),
                principal,
                term,
                linked,
                down=surgery.cost_kurus - principal,
            )
            return _with_plan(rhino, segments=(*others, big)), rhino_task

        return make

    def zero(principal: int) -> Callable[[], tuple[Outcome, Task]]:
        return resegment(ProductType.ZERO_PCT, 6, 0, principal=min(principal, s.principal_kurus))

    declines = [t for t in TASKS if t.kind == "decline"][:3]

    def declined(index: int) -> Callable[[], tuple[Outcome, Task]]:
        def make() -> tuple[Outcome, Task]:
            task = declines[index]
            return loan, task.model_copy(
                update={"truth": loan_task.truth, "expected": loan_task.expected}
            )

        return make

    def amounts(
        change: Callable[[list[Instalment]], list[Instalment]],
    ) -> Callable[[], tuple[Outcome, Task]]:
        def make() -> tuple[Outcome, Task]:
            return _replace_segment(
                loan, i, s.model_copy(update={"instalments": tuple(change(list(s.instalments)))})
            ), loan_task

        return make

    def bump(k: int, by: int) -> Callable[[list[Instalment]], list[Instalment]]:
        return lambda rows: [
            r.model_copy(update={"amount_kurus": r.amount_kurus + by}) if n == k else r
            for n, r in enumerate(rows)
        ]

    def lower_income(income: int) -> Callable[[], tuple[Outcome, Task]]:
        """Shrink the applicant's income, and with it every limit, under the plan's loans."""
        profile = loan_task.case.profile.model_copy(
            update={"monthly_net_income_kurus": income, "monthly_debt_payments_kurus": 0}
        )
        case = loan_task.case.model_copy(update={"profile": profile})
        return lambda: (loan, loan_task.model_copy(update={"case": case}))

    def poorer(below: int) -> Callable[[], tuple[Outcome, Task]]:
        """Raise the applicant's other debts until the cap is `below` kuruş under the peak."""
        envelope = assess(True, loan_task.case.profile, WORLD.scorecard, WORLD.rules)
        extra = envelope.monthly_cap_kurus - peak_month(_plan(loan)) + below
        profile = loan_task.case.profile
        debt = profile.monthly_debt_payments_kurus + extra
        case = loan_task.case.model_copy(
            update={"profile": profile.model_copy(update={"monthly_debt_payments_kurus": debt})}
        )
        return lambda: (loan, loan_task.model_copy(update={"case": case}))

    return [
        ("pathway", lambda: (_pathway(loan, _phase_cost), loan_task)),
        ("pathway", lambda: (_pathway(loan, _phase_duration), loan_task)),
        (
            "pathway",
            lambda: (
                loan.model_copy(update={"template_ids": ("dental.root_canal_crown",)}),
                loan_task,
            ),
        ),
        (
            "coverage",
            lambda: (
                _with_plan(
                    loan, segments=tuple(x for n, x in enumerate(_plan(loan).segments) if n != i)
                ),
                loan_task,
            ),
        ),
        ("coverage", lambda: (_with_plan(loan, segments=(*_plan(loan).segments, s)), loan_task)),
        (
            "coverage",
            lambda: (
                _replace_segment(
                    loan,
                    i,
                    s.model_copy(update={"principal_kurus": s.principal_kurus - 100}),
                ),
                loan_task,
            ),
        ),
        (
            "timing",
            lambda: (
                _starts(loan, lambda d: {k: v for k, v in d.items() if k != next(iter(d))}),
                loan_task,
            ),
        ),
        (
            "timing",
            lambda: (
                _starts(
                    loan, lambda d: {k: (v if n == 0 else 0) for n, (k, v) in enumerate(d.items())}
                ),
                loan_task,
            ),
        ),
        (
            "timing",
            lambda: (
                _starts(
                    loan,
                    lambda d: {
                        k: (v if n == 0 else v + 10_000) for n, (k, v) in enumerate(d.items())
                    },
                ),
                loan_task,
            ),
        ),
        ("terms", resegment(s.product, 48, rate)),
        ("terms", resegment(ProductType.CARD, 12, _envelope_rate(loan_task, ProductType.CARD))),
        (
            "terms",
            resegment(
                ProductType.IN_HOUSE,
                18,
                _envelope_rate(loan_task, ProductType.IN_HOUSE),
                day=1,
                first_month=4,
            ),
        ),
        ("bands", rhino_plan(36, 12_500_001)),
        ("bands", rhino_plan(36, 15_000_000)),
        ("bands", rhino_plan(36, 18_000_000)),
        ("subsidy", zero(1_000_001)),
        ("subsidy", zero(2_000_000)),
        ("subsidy", zero(3_000_000)),
        ("eligibility", declined(0)),
        ("eligibility", declined(1)),
        ("eligibility", declined(2)),
        ("product_scope", med_product(ProductType.IN_HOUSE, 6)),
        ("product_scope", med_product(ProductType.LINKED_LOAN, 6)),
        ("product_scope", med_product(ProductType.ZERO_PCT, 6)),
        ("limits", lower_income(500_000)),
        ("limits", lower_income(300_000)),
        ("limits", lower_income(200_000)),
        ("rates", resegment(s.product, s.term_months, rate + 1)),
        ("rates", resegment(s.product, s.term_months, 0)),
        ("rates", resegment(s.product, s.term_months, rate - 50)),
        ("instalments", amounts(bump(0, 1))),
        ("instalments", amounts(bump(-1 % len(s.instalments), -1))),
        (
            "instalments",
            amounts(
                lambda rows: [
                    r.model_copy(update={"amount_kurus": rows[0].amount_kurus}) for r in rows
                ]
            ),
        ),
        (
            "dates",
            amounts(lambda rows: [r.model_copy(update={"month": r.month + 1}) for r in rows]),
        ),
        (
            "dates",
            amounts(
                lambda rows: [
                    r.model_copy(update={"month": r.month + 2, "due_day": r.due_day + 60})
                    for r in rows
                ]
            ),
        ),
        (
            "dates",
            amounts(
                lambda rows: [
                    r.model_copy(update={"month": r.month - 1, "due_day": r.due_day - 30})
                    for r in rows
                ]
            ),
        ),
        ("monthly_cap", poorer(1)),
        ("monthly_cap", poorer(10_000)),
        ("monthly_cap", poorer(100_000)),
    ]


MUTANTS = _mutants()


def test_the_selftest_has_three_mutants_per_constraint() -> None:
    counts = {c: sum(1 for name, _ in MUTANTS if name == c) for c in CONSTRAINTS}
    assert set(counts.values()) == {3}, counts


@pytest.mark.parametrize(
    ("constraint", "make"), MUTANTS, ids=[f"{c}-{n % 3}" for n, (c, _) in enumerate(MUTANTS)]
)
def test_each_mutant_is_flagged_on_its_constraint(
    constraint: str, make: Callable[[], tuple[Outcome, Task]]
) -> None:
    outcome, task = make()
    assert constraint in {f.constraint for f in check_plan(outcome, task, WORLD)}
