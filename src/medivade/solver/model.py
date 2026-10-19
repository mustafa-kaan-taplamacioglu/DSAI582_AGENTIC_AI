"""CP-SAT model of a payment plan (`plan.solve`, spec v2 §2.1 and §2.4).

Decisions: when each phase starts; which financing option pays for each phase; the term of
each option used; how much of each option is paid up front. Hard constraints: phase order and
gaps, option limits, amount bands by term and the credit envelope's monthly cap. Objective:
total cost of credit plus a duration penalty.

The patient's hidden preferences (monthly budget, down-payment budget, an avoided product, a
finish date) are assumption literals. When no plan honours them all, the solver returns the
preferences in conflict (the infeasibility core), which is the second feedback signal of the
loop (spec v2 §2.5). An empty core means the hard constraints alone fail. A relaxed preference
is softened, not dropped: the plan goes past it by as little as possible, then costs as little
as possible. That plan is the counter-offer (decided by Kaan on 2026-10-18).

The model stays linear because the annuity factor of every (option, term) pair is precomputed:
the principal of an option is split into one variable per term, and at most one is non-zero.
Factors include the taxes on interest and are rounded up, and each term used adds the largest
kurus rounding the amortisation schedule can carry into an instalment, so the model never
under-estimates an instalment.

The solver runs on one worker with a deterministic time budget, so the same input always gives
the same plan or core (ORC-1).
"""

import math
from decimal import Decimal
from fractions import Fraction
from typing import Literal

from ortools.sat.python import cp_model
from pydantic import Field, model_validator

from medivade.domain import FinancingOption, Pathway, ProductType
from medivade.domain.base import Frozen

SCALE = 1_000_000
"""Fixed-point scale of annuity factors: kurus of instalment per kurus of principal * SCALE."""


type PreferenceName = Literal[
    "monthly_budget_kurus", "down_budget_kurus", "avoid_product", "finish_by_day"
]


class Preferences(Frozen):
    """The patient's hidden preferences that the solver enforces; None means no preference."""

    monthly_budget_kurus: int | None = Field(default=None, ge=0)
    """The most the patient pays a month, over every segment together."""
    down_budget_kurus: int | None = Field(default=None, ge=0)
    """The most the patient pays up front, over every segment together."""
    avoid_product: ProductType | None = None
    finish_by_day: int | None = Field(default=None, ge=0)
    """The day by which every phase has ended."""
    relaxed: tuple[PreferenceName, ...] = ()
    """Softened preferences, in the order they were given up: the least important first. The
    overshoot of the last one is minimised first, then the one before it, then the cost."""

    @model_validator(mode="after")
    def _relaxed_are_set_and_distinct(self) -> "Preferences":
        unset = [name for name in self.relaxed if getattr(self, name) is None]
        if unset or len(set(self.relaxed)) != len(self.relaxed):
            raise ValueError(f"relaxed must name set preferences once each: {self.relaxed}")
        return self


class SolverSettings(Frozen):
    horizon_days: int = Field(default=730, gt=0)
    max_deterministic_time: float = Field(default=10.0, gt=0)
    duration_weight_kurus_per_day: int = Field(default=0, ge=0)


class SegmentChoice(Frozen):
    product: ProductType
    phase_ids: tuple[str, ...]
    term_months: int
    monthly_rate_bp: int
    principal_kurus: int
    down_payment_kurus: int


class Solution(Frozen):
    status: Literal["optimal", "feasible"]
    phase_starts: dict[str, int]
    segments: tuple[SegmentChoice, ...]
    approx_peak_monthly_kurus: int
    """An upper bound on any month's total instalment: rounded-up factors plus rounding margins."""
    objective: int
    wall_time_s: float
    deterministic_time: float


class Infeasible(Frozen):
    reason: str
    core: tuple[PreferenceName, ...]
    """Preferences that cannot hold together; empty when the hard constraints alone fail."""
    wall_time_s: float


class SolverError(RuntimeError):
    """The model is invalid, or the time budget ran out before any plan was found."""


def annuity_factor_scaled(
    monthly_rate_bp: int, term_months: int, taxes_on_interest: tuple[Decimal, ...] = ()
) -> int:
    """ceil(SCALE * r(1+r)^n / ((1+r)^n - 1)), computed exactly with fractions, where r is the
    monthly rate once the taxes on interest are added (finance.gross_rate)."""
    if monthly_rate_bp == 0:
        return math.ceil(Fraction(SCALE, term_months))
    rate = Fraction(monthly_rate_bp, 10_000) * (1 + sum(map(Fraction, taxes_on_interest)))
    growth = (1 + rate) ** term_months
    return math.ceil(SCALE * rate * growth / (growth - 1))


def rounding_margin_kurus(
    monthly_rate_bp: int, term_months: int, taxes_on_interest: tuple[Decimal, ...] = ()
) -> int:
    """The most an instalment of `finance.amortisation_schedule` can exceed the exact level
    payment. Each month the level payment, the interest and every tax are rounded to the
    kurus; the error stays in the balance, grows at the gross rate, and the last instalment
    repays it. Adding this keeps the solver from ever under-estimating an instalment."""
    if monthly_rate_bp == 0:
        per_month = Fraction(0)
        growth = Fraction(1)
    else:
        tax_rates = [Fraction(t) for t in taxes_on_interest]
        per_month = Fraction(1, 2) * (1 + sum(tax_rates)) + Fraction(len(tax_rates), 2)
        growth = 1 + Fraction(monthly_rate_bp, 10_000) * (1 + sum(tax_rates))
    carried = sum(growth**month for month in range(1, term_months))
    return math.ceil((Fraction(1, 2) + per_month) * carried + per_month)


def _term_caps(option: FinancingOption) -> dict[int, int]:
    """Largest principal allowed at each usable term: the limit, tightened by the bands."""
    caps: dict[int, int] = {}
    for term in option.terms_months:
        try:
            band_cap = option.max_principal_for_term(term)
        except ValueError:
            continue
        caps[term] = option.limit_kurus if band_cap is None else min(option.limit_kurus, band_cap)
    return caps


def _minimal_core(
    model: cp_model.CpModel,
    solver: cp_model.CpSolver,
    assumptions: dict[PreferenceName, cp_model.IntVar],
) -> tuple[tuple[PreferenceName, ...], float]:
    """Shrink CP-SAT's core, which need not be minimal, by deletion: a preference stays only if
    the others in the core can hold without it. Also returns the wall time of the re-solves."""
    found = set(solver.sufficient_assumptions_for_infeasibility())
    core = [name for name, literal in assumptions.items() if literal.index in found]
    spent = 0.0
    for name in list(core):
        trial = [kept for kept in core if kept != name]
        model.clear_assumptions()
        model.add_assumptions(assumptions[kept] for kept in trial)
        status = solver.solve(model)
        spent += solver.wall_time
        if status == cp_model.INFEASIBLE:
            core = trial
        elif status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            raise SolverError(f"core check ended with status {solver.status_name(status)}")
    return tuple(core), spent


def solve(
    pathway: Pathway,
    options: tuple[FinancingOption, ...],
    *,
    max_monthly_kurus: int,
    preferences: Preferences,
    settings: SolverSettings,
) -> Solution | Infeasible:
    """`max_monthly_kurus` is the credit envelope's cap, a hard constraint."""
    phases = pathway.phases
    unpayable = [p.id for p in phases if not any(p.id in o.phase_ids for o in options)]
    if unpayable:
        return Infeasible(
            reason=f"no financing option may pay phases {unpayable}", core=(), wall_time_s=0.0
        )

    model = cp_model.CpModel()
    horizon = settings.horizon_days
    longest = max(p.duration_days for p in phases)
    start = {p.id: model.new_int_var(0, horizon, f"start[{p.id}]") for p in phases}
    duration = {p.id: p.duration_days for p in phases}
    makespan = model.new_int_var(0, horizon + longest, "makespan")
    for phase in phases:
        for dependency in phase.depends_on:
            ready = start[dependency] + duration[dependency]
            model.add(start[phase.id] >= ready + phase.min_gap_days)
            if phase.max_gap_days is not None:
                model.add(start[phase.id] <= ready + phase.max_gap_days)
        model.add(makespan >= start[phase.id] + phase.duration_days)

    total = pathway.total_cost_kurus
    pays: dict[tuple[str, int], cp_model.IntVar] = {}
    for phase in phases:
        literals = []
        for j, option in enumerate(options):
            if phase.id in option.phase_ids:
                pays[phase.id, j] = model.new_bool_var(f"pays[{phase.id},{j}]")
                literals.append(pays[phase.id, j])
        model.add_exactly_one(literals)

    downs: list[cp_model.IntVar] = []
    monthly_terms: list[cp_model.LinearExprT] = []
    monthly_coefficients: list[int] = []
    interest_coefficients: list[int] = []
    margin_terms: list[cp_model.LinearExprT] = []
    margin_coefficients: list[int] = []
    term_choice: dict[tuple[int, int], cp_model.IntVar] = {}
    principal_at: dict[tuple[int, int], cp_model.IntVar] = {}
    for j, option in enumerate(options):
        assigned = [(p, pays[p.id, j]) for p in phases if (p.id, j) in pays]
        if not assigned:
            continue
        used = model.new_bool_var(f"used[{j}]")
        for _, literal in assigned:
            model.add_implication(literal, used)
        model.add_bool_or([literal for _, literal in assigned]).only_enforce_if(used)
        financed = cp_model.LinearExpr.weighted_sum(
            [literal for _, literal in assigned], [p.cost_kurus for p, _ in assigned]
        )
        down = model.new_int_var(0, total, f"down[{j}]")
        model.add(down <= financed)
        downs.append(down)
        caps = _term_caps(option)
        choices = []
        for term, cap in caps.items():
            choice = model.new_bool_var(f"term[{j},{term}]")
            principal = model.new_int_var(0, cap, f"principal[{j},{term}]")
            model.add(principal <= cap * choice)
            term_choice[j, term] = choice
            principal_at[j, term] = principal
            choices.append(choice)
            factor = annuity_factor_scaled(option.monthly_rate_bp, term, option.taxes_on_interest)
            monthly_terms.append(principal)
            monthly_coefficients.append(factor)
            interest_coefficients.append(factor * term - SCALE)
            margin = rounding_margin_kurus(option.monthly_rate_bp, term, option.taxes_on_interest)
            margin_terms.append(choice)
            margin_coefficients.append(margin * SCALE)
        model.add(cp_model.LinearExpr.sum(choices) == used)
        model.add(cp_model.LinearExpr.sum([principal_at[j, t] for t in caps]) == financed - down)

    monthly = cp_model.LinearExpr.weighted_sum(
        monthly_terms, monthly_coefficients
    ) + cp_model.LinearExpr.weighted_sum(margin_terms, margin_coefficients)
    model.add(monthly <= max_monthly_kurus * SCALE)

    assumptions: dict[PreferenceName, cp_model.IntVar] = {}
    overshoot: dict[PreferenceName, cp_model.IntVar] = {}

    def prefer(name: PreferenceName, value: cp_model.LinearExprT, bound: int, most: int) -> None:
        """value <= bound: an assumption, or, once relaxed, an overshoot to minimise."""
        if name in preferences.relaxed:
            overshoot[name] = model.new_int_var(0, most, f"overshoot[{name}]")
            model.add(overshoot[name] >= value - bound)
        else:
            assumptions[name] = model.new_bool_var(f"prefer[{name}]")
            model.add(value <= bound).only_enforce_if(assumptions[name])

    if preferences.monthly_budget_kurus is not None:
        budget = preferences.monthly_budget_kurus * SCALE
        prefer("monthly_budget_kurus", monthly, budget, max_monthly_kurus * SCALE)
    if preferences.down_budget_kurus is not None:
        down_total = cp_model.LinearExpr.sum(downs)
        prefer("down_budget_kurus", down_total, preferences.down_budget_kurus, total)
    if preferences.avoid_product is not None:
        phase_cost = {p.id: p.cost_kurus for p in phases}
        avoided = [
            (literal, phase_cost[pid])
            for (pid, j), literal in pays.items()
            if options[j].product is preferences.avoid_product
        ]
        financed_by_avoided = cp_model.LinearExpr.weighted_sum(
            [literal for literal, _ in avoided], [cost for _, cost in avoided]
        )
        if "avoid_product" in preferences.relaxed:
            prefer("avoid_product", financed_by_avoided, 0, total)
        else:
            assumptions["avoid_product"] = model.new_bool_var("prefer[avoid_product]")
            for literal, _ in avoided:
                model.add_implication(assumptions["avoid_product"], ~literal)
    if preferences.finish_by_day is not None:
        prefer("finish_by_day", makespan, preferences.finish_by_day, horizon + longest)
    model.add_assumptions(assumptions.values())
    interest = cp_model.LinearExpr.weighted_sum(monthly_terms, interest_coefficients)
    credit_cost = interest + settings.duration_weight_kurus_per_day * SCALE * makespan

    solver = cp_model.CpSolver()
    solver.parameters.num_workers = 1
    solver.parameters.random_seed = 0
    solver.parameters.max_deterministic_time = settings.max_deterministic_time
    stages = [overshoot[name] for name in reversed(preferences.relaxed)]
    wall_time = deterministic_time = 0.0
    proven = True
    for stage, objective in enumerate([*stages, credit_cost]):
        model.minimize(objective)
        status = solver.solve(model)
        wall_time += solver.wall_time
        deterministic_time += solver.deterministic_time
        if status == cp_model.INFEASIBLE:
            core, spent = _minimal_core(model, solver, assumptions)
            reason = (
                f"preferences {list(core)} cannot all hold"
                if core
                else "the hard constraints cannot all hold"
            )
            return Infeasible(reason=reason, core=core, wall_time_s=wall_time + spent)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            raise SolverError(f"CP-SAT ended with status {solver.status_name(status)}")
        proven = proven and status == cp_model.OPTIMAL
        if stage < len(stages):
            model.add(stages[stage] <= solver.value(stages[stage]))

    segments = []
    for j, option in enumerate(options):
        chosen = [
            t
            for t in _term_caps(option)
            if (j, t) in term_choice and solver.boolean_value(term_choice[j, t])
        ]
        if not chosen:
            continue
        term = chosen[0]
        phase_ids = tuple(
            p.id for p in phases if (p.id, j) in pays and solver.boolean_value(pays[p.id, j])
        )
        financed_value = sum(p.cost_kurus for p in phases if p.id in phase_ids)
        principal_value = solver.value(principal_at[j, term])
        segments.append(
            SegmentChoice(
                product=option.product,
                phase_ids=phase_ids,
                term_months=term,
                monthly_rate_bp=option.monthly_rate_bp,
                principal_kurus=principal_value,
                down_payment_kurus=financed_value - principal_value,
            )
        )
    return Solution(
        status="optimal" if proven else "feasible",
        phase_starts={p.id: solver.value(start[p.id]) for p in phases},
        segments=tuple(segments),
        approx_peak_monthly_kurus=math.ceil(solver.value(monthly) / SCALE),
        objective=round(solver.objective_value),
        wall_time_s=wall_time,
        deterministic_time=deterministic_time,
    )
