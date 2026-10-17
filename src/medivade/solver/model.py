"""CP-SAT model of a payment plan (AGT-4, spec §2.6).

Decisions: when each phase starts; which financing option pays for each phase; the term of
each option used; how much of each option is paid up front. Constraints: phase order and gaps,
option limits, amount bands by term, the down-payment cap and the monthly cap. Objective: total
cost of credit plus a duration penalty.

The model stays linear because the annuity factor of every (option, term) pair is precomputed:
the principal of an option is split into one variable per term, and at most one is non-zero.
Factors are rounded up, so the model never under-estimates an instalment.

This is the W1 gate version. Preferences as assumption literals and the infeasibility core
follow in W2. The solver runs on one worker with a deterministic time budget, so the same input
always gives the same plan (ORC-1).
"""

import math
from fractions import Fraction
from typing import Literal

from ortools.sat.python import cp_model
from pydantic import Field

from medivade.domain import FinancingOption, Pathway, ProductType
from medivade.domain.base import Frozen

SCALE = 1_000_000
"""Fixed-point scale of annuity factors: kuruş of instalment per kuruş of principal * SCALE."""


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
    """Sum of every segment's instalment, from the rounded-up factors (an upper bound)."""
    objective: int
    wall_time_s: float
    deterministic_time: float


class Infeasible(Frozen):
    reason: str
    wall_time_s: float


class SolverError(RuntimeError):
    """The model is invalid, or the time budget ran out before any plan was found."""


def annuity_factor_scaled(monthly_rate_bp: int, term_months: int) -> int:
    """ceil(SCALE * r(1+r)^n / ((1+r)^n - 1)), computed exactly with fractions."""
    if monthly_rate_bp == 0:
        return math.ceil(Fraction(SCALE, term_months))
    rate = Fraction(monthly_rate_bp, 10_000)
    growth = (1 + rate) ** term_months
    return math.ceil(SCALE * rate * growth / (growth - 1))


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


def solve(
    pathway: Pathway,
    options: tuple[FinancingOption, ...],
    *,
    max_monthly_kurus: int,
    max_down_kurus: int,
    settings: SolverSettings,
) -> Solution | Infeasible:
    phases = pathway.phases
    unpayable = [p.id for p in phases if not any(p.id in o.phase_ids for o in options)]
    if unpayable:
        return Infeasible(reason=f"no financing option may pay phases {unpayable}", wall_time_s=0.0)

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
            factor = annuity_factor_scaled(option.monthly_rate_bp, term)
            monthly_terms.append(principal)
            monthly_coefficients.append(factor)
            interest_coefficients.append(factor * term - SCALE)
        model.add(cp_model.LinearExpr.sum(choices) == used)
        model.add(cp_model.LinearExpr.sum([principal_at[j, t] for t in caps]) == financed - down)

    model.add(cp_model.LinearExpr.sum(downs) <= max_down_kurus)
    monthly = cp_model.LinearExpr.weighted_sum(monthly_terms, monthly_coefficients)
    model.add(monthly <= max_monthly_kurus * SCALE)
    interest = cp_model.LinearExpr.weighted_sum(monthly_terms, interest_coefficients)
    model.minimize(interest + settings.duration_weight_kurus_per_day * SCALE * makespan)

    solver = cp_model.CpSolver()
    solver.parameters.num_workers = 1
    solver.parameters.random_seed = 0
    solver.parameters.max_deterministic_time = settings.max_deterministic_time
    status = solver.solve(model)
    if status == cp_model.INFEASIBLE:
        return Infeasible(reason="constraints cannot all hold", wall_time_s=solver.wall_time)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        raise SolverError(f"CP-SAT ended with status {solver.status_name(status)}")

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
        status="optimal" if status == cp_model.OPTIMAL else "feasible",
        phase_starts={p.id: solver.value(start[p.id]) for p in phases},
        segments=tuple(segments),
        approx_peak_monthly_kurus=math.ceil(solver.value(monthly) / SCALE),
        objective=round(solver.objective_value),
        wall_time_s=solver.wall_time,
        deterministic_time=solver.deterministic_time,
    )
