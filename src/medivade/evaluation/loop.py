"""How the feedback loop and the planning of P's rows ran, read from their traces
(plan/paper-results.md). These statistics are descriptive; prereg.md does not fix them.

A round is one run of the Planner; the next round starts at its first reply after it reported.
What ended a round is the first of these once the report's own tool calls had run, the check
and the offer being the dispatcher's (AS-4), not an agent's:
- `infeasible`: the Planner reported no plan, or one it never made;
- `violations`: rules_check found some on the plan;
- `rejected`: the patient countered or rejected the offer;
- `accepted`: the patient accepted it.
A round the run ends inside has no signal. A signal followed by another round is a revision; a
signal at the round where a stop rule ended the loop (four rounds, or the same violations
twice) went unanswered, which is all P - feedback can do with one. A round the graph started
with no signal before it, by planning twice or planning after an acceptance, is unprompted.

The dispatcher keeps its own revision log (`memory.revisions`), written by its comply step. The
reading equals that log except on graphs that repeat, skip or reorder steps:
- the log's entries at round 0 (comply before any plan) and its second entries for a round
  (comply run again) are left out, since neither starts or ends a Planner round;
- a no-plan report is its round's signal even where no comply step runs to log it: a second
  plan step comes first, or comply is skipped.

The graph is the one the Orchestrator emitted, as step types and edges: step IDs are the model's
own names, so two graphs with the same steps under other names are the same graph.
"""

from collections import Counter
from collections.abc import Sequence
from typing import Literal

from pydantic import ValidationError

from medivade.agents.graph import TaskGraph
from medivade.agents.system import MAX_ROUNDS, PlanReport
from medivade.domain.base import Frozen
from medivade.evaluation.scoring import Score
from medivade.replay import PLAN_TOOLS, replay
from medivade.trace import Event

type Trigger = Literal["infeasible", "violations", "rejected"]
type Signal = Trigger | Literal["accepted"]
TRIGGERS: tuple[Trigger, ...] = ("infeasible", "violations", "rejected")
type StepShape = tuple[str, str, str, tuple[str, ...]]
"""A step as its type, its `when`, its `unless` ("" for none) and the types it comes after."""


class Round(Frozen):
    number: int
    signal: Signal | None


class TaskLoop(Frozen):
    rounds: tuple[Round, ...]
    graph: tuple[StepShape, ...] | None
    """None when no graph was emitted: P - plan's fixed graph, or a run that ended first."""


def _shape(graph: TaskGraph) -> tuple[StepShape, ...]:
    types = {s.id: s.type for s in graph.steps}
    return tuple(
        sorted(
            (s.type, s.when or "", s.unless or "", tuple(sorted(types[a] for a in s.after)))
            for s in graph.steps
        )
    )


def task_loop(events: list[Event]) -> TaskLoop:
    found = replay(events)
    rounds: list[Round] = []
    made: set[str] = set()
    reported = False
    pending: PlanReport | None = None
    """The Planner's report, judged once the tool calls of the same reply have run."""

    def end(signal: Signal) -> None:
        rounds[-1] = rounds[-1].model_copy(update={"signal": signal})

    def judge() -> None:
        nonlocal pending
        if pending is not None and pending.plan_id not in made:
            end("infeasible")
        pending = None

    for turn in found.turns:
        if not (turn.kind == "tool" and turn.actor == "Planner" and not turn.by_code):
            judge()
        if turn.kind == "llm" and turn.actor == "Planner":
            if not rounds or reported:
                rounds.append(Round(number=len(rounds) + 1, signal=None))
                reported = False
            reports: list[PlanReport] = []
            for call in turn.calls:
                if call.name == "report_plan":
                    try:
                        reports.append(PlanReport.model_validate(call.arguments))
                    except ValidationError:
                        continue
            if reports:
                reported, pending = True, reports[-1]
            continue
        if turn.kind != "tool" or turn.is_error:
            continue
        if turn.tool in PLAN_TOOLS and "plan_id" in turn.result:
            made.add(str(turn.result["plan_id"]))
        # The loop's check and offer are the dispatcher's, made by code on the round's plan once
        # the Planner has reported it; an agent's offer is not part of the loop. The first
        # signal ends the round.
        if not rounds or rounds[-1].signal is not None or not turn.by_code:
            continue
        if turn.tool == "rules_check" and turn.result.get("violations"):
            end("violations")
        elif turn.tool == "patient_ask" and "offer_plan_id" in turn.arguments:
            end("accepted" if turn.result.get("decision") == "accept" else "rejected")
    judge()
    graph = _shape(found.graph) if found.graph_source == "orchestrator" and found.graph else None
    return TaskLoop(rounds=tuple(rounds), graph=graph)


class Loop(Frozen):
    """A row's loop over its tasks."""

    rounds: dict[int, int]
    """Tasks by the number of rounds they used."""
    solved: dict[int, int]
    """Successes by the number of rounds they used."""
    revisions: dict[Trigger, int]
    """Signals followed by another round."""
    unanswered: dict[Trigger, int]
    """Signals at the round where a stop rule ended the loop."""
    unprompted: int
    """Rounds the graph started with no signal before them."""
    graphs: dict[str, int] | None
    """Distinct emitted graphs per vertical; None when the row's graph is fixed."""
    distinct_graphs: int | None


def loop_of(scores: Sequence[Score], loops: Sequence[TaskLoop]) -> Loop | None:
    """None for a row without a Planner."""
    if not any(t.rounds for t in loops):
        return None
    pairs = list(zip(scores, loops, strict=True))
    revisions: Counter[Trigger] = Counter()
    unanswered: Counter[Trigger] = Counter()
    unprompted = 0
    for t in loops:
        for r in t.rounds[:-1]:
            if r.signal is None or r.signal == "accepted":
                unprompted += 1
            else:
                revisions[r.signal] += 1
        last = t.rounds[-1].signal if t.rounds else None
        if last is not None and last != "accepted":
            unanswered[last] += 1
    shapes: dict[str, set[tuple[StepShape, ...]]] = {}
    for s, t in pairs:
        if t.graph is not None:
            shapes.setdefault(s.vertical, set()).add(t.graph)
    return Loop(
        rounds={k: sum(1 for t in loops if len(t.rounds) == k) for k in range(MAX_ROUNDS + 1)},
        solved={
            k: sum(1 for s, t in pairs if s.success and len(t.rounds) == k)
            for k in range(MAX_ROUNDS + 1)
        },
        revisions={g: revisions[g] for g in TRIGGERS},
        unanswered={g: unanswered[g] for g in TRIGGERS},
        unprompted=unprompted,
        graphs={v: len(found) for v, found in sorted(shapes.items())} if shapes else None,
        distinct_graphs=len(set().union(*shapes.values())) if shapes else None,
    )
