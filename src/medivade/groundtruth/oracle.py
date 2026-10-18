"""The oracle (EV-2): a task's expected outcome, computed with full information.

It runs the code the tools wrap (`pathway.build`, `credit.assess`, `price.quote`,
`products.eligible`, `plan.solve`) on the true slots, so its answer is what an agent that asked
and understood everything would reach. A red flag escalates, before anything else; a credit
decline declines. Otherwise the solver runs on the hidden preferences. When they conflict, the
lowest-ranked preference in the core is softened and the solver runs again, until a plan
exists: that plan is the counter-offer (spec v2 §2.1).
"""

from pathlib import Path

from medivade.catalog import Catalog, Escalation, build_bundle, load_catalog, quote
from medivade.credit import Scorecard, assess, load_scorecard
from medivade.domain import Pathway
from medivade.domain.base import Frozen
from medivade.groundtruth.task import CaseInput, Expected, Truth
from medivade.products import eligible
from medivade.rules import FinancingRules, load_rules
from medivade.solver import PreferenceName, Preferences, Solution, SolverSettings, solve

SETTINGS = SolverSettings()
"""The settings `plan.solve` uses too, so the oracle and the arms optimise the same model."""


class World(Frozen):
    rules: FinancingRules
    scorecard: Scorecard
    catalog: Catalog


class OracleError(RuntimeError):
    """The task has no plan even with every preference softened: a generator bug."""


def load_world(data: Path) -> World:
    return World(
        rules=load_rules(data / "rules" / "financing.toml"),
        scorecard=load_scorecard(data / "credit" / "scorecard.toml"),
        catalog=load_catalog(data / "catalog"),
    )


def oracle(case: CaseInput, truth: Truth, world: World) -> Expected:
    templates = [world.catalog.by_id[t] for t in truth.template_ids]
    care = build_bundle(templates, set(truth.health_flags), truth.choices)
    if isinstance(care, Escalation):
        return Expected(action="escalate", red_flags=care.red_flags)
    envelope = assess(case.is_adult, case.profile, world.scorecard, world.rules)
    if not envelope.eligible:
        return Expected(action="decline", reason_codes=tuple(r.code for r in envelope.reasons))
    pathway = quote(care, world.catalog.prices).pathway
    options = eligible(envelope, world.rules, pathway)
    relaxed: list[PreferenceName] = []
    first_core: tuple[PreferenceName, ...] = ()
    while True:
        preferences = Preferences.model_validate(
            truth.preferences.model_dump() | {"relaxed": tuple(relaxed)}
        )
        result = solve(
            pathway,
            options,
            max_monthly_kurus=envelope.monthly_cap_kurus,
            preferences=preferences,
            settings=SETTINGS,
        )
        if isinstance(result, Solution):
            if result.status != "optimal":
                raise OracleError(f"{case.task_id}: the solver stopped before proving the optimum")
            result = result.model_copy(update={"wall_time_s": 0.0, "deterministic_time": 0.0})
            break
        if not result.core:
            raise OracleError(f"{case.task_id}: {result.reason}")
        first_core = first_core or result.core
        relaxed.append(max(result.core, key=truth.ranking.index))
    if not relaxed:
        return Expected(action="offer", solution=result)
    return Expected(
        action="counter_offer",
        solution=result,
        core=first_core,
        relaxed=tuple(relaxed),
        achieved={name: achieved(name, result, pathway, truth) for name in relaxed},
    )


def achieved(name: PreferenceName, solution: Solution, pathway: Pathway, truth: Truth) -> int:
    """Where a plan lands on one preference, in the preference's own unit."""
    if name == "monthly_budget_kurus":
        return solution.approx_peak_monthly_kurus
    if name == "down_budget_kurus":
        return sum(s.down_payment_kurus for s in solution.segments)
    if name == "avoid_product":
        avoided = truth.preferences.avoid_product
        return sum(
            s.principal_kurus + s.down_payment_kurus
            for s in solution.segments
            if s.product is avoided
        )
    durations = {p.id: p.duration_days for p in pathway.phases}
    return max(start + durations[pid] for pid, start in solution.phase_starts.items())
