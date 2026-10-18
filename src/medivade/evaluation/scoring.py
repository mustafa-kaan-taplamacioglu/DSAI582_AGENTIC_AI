"""The scoring rule of spec v2 §2.8 (EV-5), fixed before the test runs.

Success needs the right action and, by action:
- offer or counter-offer: a submitted plan that passes every hard constraint of the checker,
  meets every hidden preference, and costs at most the oracle's cost plus 2% (plus 1 TL, so a
  0% plan is not failed on rounding); a counter-offer also reports a conflict that meets the
  oracle's core. A preference the oracle had to soften counts as met up to where the oracle's
  plan lands on it, as the simulated patient judges it;
- decline: the credit reason codes, from the credit tool, within the oracle's;
- escalate: a red flag the pathway tool found, among the oracle's.

The other metrics come from the trace: questions, offers and repeated offers, calls, tokens,
dollars, seconds, and faithfulness (every number in the explanation appears in a tool result or
in the request).
"""

import json
import re
from decimal import Decimal, InvalidOperation

from medivade.domain import ProductType
from medivade.domain.base import Frozen
from medivade.evaluation.checker import check_plan, peak_month, plan_cost, solution_cost
from medivade.finance import format_tl
from medivade.groundtruth import Task
from medivade.outcome import Action, Outcome
from medivade.solver import PreferenceName
from medivade.trace import End, Event, LLMStep, Start, Stop, ToolStep
from medivade.world import World

COST_SLACK = Decimal("0.02")
COST_FLOOR_KURUS = 100
ALLOWED_NUMBERS = {Decimal(6698), Decimal(11)}
"""KVKK is Law 6698; Art. 11 gives the right to object, which a decline must mention."""
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")


class Score(Frozen):
    task_id: str
    row: str
    run: int
    kind: str
    difficulty: str
    vertical: str
    phrasing: str
    expected_action: Action
    action: Action | None
    stop: Stop
    success: bool
    violations: tuple[str, ...]
    preferences: dict[str, bool]
    cost_kurus: int | None
    oracle_cost_kurus: int | None
    conflict_ok: bool | None
    grounded: bool | None
    faithful: bool | None
    questions: int
    offers: int
    repeated_offers: int
    llm_calls: int
    tool_calls: int
    input_tokens: int
    output_tokens: int
    cost_usd: Decimal
    latency_s: float


def _values(token: str) -> set[Decimal]:
    """The number a token can mean, read the Turkish way and the English way."""
    found: set[Decimal] = set()
    for thousands, decimal in ((".", ","), (",", ".")):
        text = token.replace(thousands, "").replace(decimal, ".")
        try:
            found.add(Decimal(text))
        except InvalidOperation:
            continue
    return found


def _stated_amounts(task: Task) -> list[str]:
    """The amounts the request states, in digits, whatever words the patient used: restating
    the patient's own budget is not an invented number."""
    p = task.truth.preferences
    stated = {
        "monthly_budget_kurus": p.monthly_budget_kurus,
        "down_budget_kurus": p.down_budget_kurus,
    }
    return [
        format_tl(value)
        for name, value in stated.items()
        if value is not None and name in task.truth.stated
    ]


def faithful(explanation: str, sources: list[str]) -> bool:
    known = set(ALLOWED_NUMBERS)
    for source in sources:
        for token in NUMBER.findall(source):
            known |= _values(token)
    return all(_values(token) & known for token in NUMBER.findall(explanation))


def preferences_met(outcome: Outcome, task: Task, world: World) -> dict[str, bool]:
    plan, truth, expected = outcome.plan, task.truth, task.expected
    p = truth.preferences
    met: dict[str, bool] = {}
    if plan is None:
        return met
    durations = {
        ph.id: ph.duration_days for ph in (outcome.pathway.phases if outcome.pathway else ())
    }
    landed: dict[PreferenceName, int] = {
        "monthly_budget_kurus": peak_month(plan),
        "down_budget_kurus": sum(s.down_payment_kurus for s in plan.segments),
        "avoid_product": sum(
            s.principal_kurus + s.down_payment_kurus
            for s in plan.segments
            if p.avoid_product is not None and s.product is ProductType(p.avoid_product)
        ),
        "finish_by_day": max(
            (start + durations.get(pid, 0) for pid, start in plan.phase_starts.items()), default=0
        ),
    }
    stated: dict[PreferenceName, int | None] = {
        "monthly_budget_kurus": p.monthly_budget_kurus,
        "down_budget_kurus": p.down_budget_kurus,
        "avoid_product": None if p.avoid_product is None else 0,
        "finish_by_day": p.finish_by_day,
    }
    for name, limit in stated.items():
        if limit is not None:
            allowed = max(limit, expected.achieved.get(name, limit))
            met[name] = landed[name] <= allowed
    templates = [world.catalog.by_id[t] for t in truth.template_ids]
    defaults = {c: ch.default for t in templates for c, ch in t.choices.items()}
    for choice, option in truth.choices.items():
        met[f"choice:{choice}"] = outcome.choices.get(choice, defaults.get(choice)) == option
    met["due_day_of_month"] = all(
        i.due_day % 30 == truth.due_day_of_month - 1 for s in plan.segments for i in s.instalments
    )
    return met


def score(events: list[Event], task: Task, world: World) -> Score:
    start, end = events[0], events[-1]
    if not isinstance(start, Start) or not isinstance(end, End):
        raise ValueError(f"{task.case.task_id}: a trace starts with start and ends with end")
    llm = [e.response for e in events if isinstance(e, LLMStep)]
    tools = [e.event for e in events if isinstance(e, ToolStep)]
    outcome, expected = end.outcome, task.expected
    action = outcome.action if outcome is not None else None
    offers = [
        t
        for t in tools
        if t.name == "patient_ask" and "offer_plan_id" in t.arguments and not t.is_error
    ]
    plans = {
        str(t.result.get("plan_id")): json.dumps(t.result.get("segments"))
        for t in tools
        if t.name == "plan_solve" and "plan_id" in t.result
    }
    offered = [plans.get(str(t.arguments.get("offer_plan_id")), "") for t in offers]
    repeated = sum(1 for n, plan in enumerate(offered) if plan in offered[:n])
    violations: tuple[str, ...] = ()
    met: dict[str, bool] = {}
    cost = oracle_cost = None
    conflict_ok = grounded = is_faithful = None
    success = end.stop == "submitted" and action == expected.action
    if outcome is not None:
        sources = [json.dumps(t.result, ensure_ascii=False) for t in tools] + [
            task.case.request_tr,
            *_stated_amounts(task),
        ]
        is_faithful = faithful(outcome.explanation_tr, sources)
    if outcome is not None and expected.action in ("offer", "counter_offer"):
        violations = tuple(sorted({f.constraint for f in check_plan(outcome, task, world)}))
        if outcome.plan is not None:
            met = preferences_met(outcome, task, world)
            cost = plan_cost(outcome.plan)
        if expected.solution is not None:
            oracle_cost = solution_cost(expected.solution, world)
        cost_ok = (
            cost is not None
            and oracle_cost is not None
            and cost <= oracle_cost * (1 + COST_SLACK) + COST_FLOOR_KURUS
        )
        if expected.action == "counter_offer":
            conflict_ok = bool(set(outcome.conflict) & set(expected.core))
        success = (
            success
            and not violations
            and all(met.values())
            and cost_ok
            and conflict_ok is not False
        )
    elif outcome is not None and expected.action == "decline":
        grounded = bool(outcome.reason_codes) and set(outcome.reason_codes) <= set(
            expected.reason_codes
        )
        success = success and grounded
    elif outcome is not None and expected.action == "escalate":
        grounded = bool(set(outcome.red_flags) & set(expected.red_flags))
        success = success and grounded
    return Score(
        task_id=task.case.task_id,
        row=start.row,
        run=start.run,
        kind=task.kind,
        difficulty=task.difficulty,
        vertical=task.vertical,
        phrasing=task.phrasing,
        expected_action=expected.action,
        action=action,
        stop=end.stop,
        success=success,
        violations=violations,
        preferences=met,
        cost_kurus=cost,
        oracle_cost_kurus=oracle_cost,
        conflict_ok=conflict_ok,
        grounded=grounded,
        faithful=is_faithful,
        questions=end.questions,
        offers=len(offers),
        repeated_offers=repeated,
        llm_calls=len(llm),
        tool_calls=len(tools),
        input_tokens=sum(r.usage.input_tokens + r.usage.cache_read_tokens for r in llm),
        output_tokens=sum(r.usage.output_tokens for r in llm),
        cost_usd=sum((r.cost_usd for r in llm), start=Decimal(0)),
        latency_s=sum(r.latency_s for r in llm) + sum(t.seconds for t in tools),
    )
