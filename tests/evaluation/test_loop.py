"""The loop statistics of plan/paper-results.md: on each scripted path of P's feedback loop
(AS-4), the rounds and signals read from the trace are the expected ones, and they equal P's
own revision log less the entries that start or end no Planner round (round 0, and a second
entry for a round), except where a no-plan report has no comply step to log it."""

from typing import NamedTuple

import pytest
from pydantic import JsonValue
from support.agents import (
    WORLD,
    RoleScript,
    Turn,
    Violating,
    _clinical,
    _explain,
    _intake,
    _session,
    _solve,
    _task,
)
from support.outcomes import proposal_of
from support.scores import score_of

from medivade.agents.graph import FIXED, Condition, Step, StepType, TaskGraph
from medivade.agents.memory import Revision
from medivade.agents.orchestrator import ORCHESTRATOR
from medivade.agents.system import (
    ASK,
    CLINICAL,
    EXPLAINER,
    INTAKE,
    PLANNER,
    PLANNER_PROPOSE,
    CaseRun,
    MultiAgent,
)
from medivade.evaluation.loop import TRIGGERS, Round, Signal, TaskLoop, loop_of, task_loop
from medivade.groundtruth import Task
from medivade.llm.types import JsonObject, LLMRequest, Message
from medivade.runner import SimulatedPatient
from medivade.tools.toolbox import CaseFile, Toolbox, ToolEvent
from medivade.trace import End, Event, LLMStep, Start, ToolStep

type ChainStep = tuple[StepType, Condition | None, Condition | None]
"""A step of `_chain`: its type, its `when` and its `unless`."""


class LoopPath(NamedTuple):
    name: str
    task: Task
    planner: dict[str, list[Turn]]
    signals: list[Signal | None]
    feedback: bool = True
    solver: bool = True
    bad: frozenset[str] = frozenset()
    """The plans rules_check finds violations on."""
    graph: TaskGraph = FIXED
    logged: bool = True
    """False where a no-plan report has no comply step after it to log it."""
    ask: list[Turn] | None = None
    """Intake's ask agent, when the graph runs it after a plan."""


def _chain(*steps: ChainStep) -> TaskGraph:
    """A graph that runs intake, clinical and credit, then the given steps one after another,
    then explain: the shapes the Orchestrator may emit (when, unless)."""
    found: list[Step] = []
    head: list[ChainStep] = [
        ("intake", None, None),
        ("clinical", None, None),
        ("credit", None, None),
    ]
    tail: ChainStep = ("explain", None, None)
    for i, (kind, when, unless) in enumerate([*head, *steps, tail]):
        after = (found[-1].id,) if found else ()
        found.append(Step(id=f"{kind}{i}", type=kind, after=after, when=when, unless=unless))
    return TaskGraph(steps=tuple(found))


def _counters(task: Task, rounds: int) -> list[Turn]:
    """Each round drops the down budget the patient insists on, so the patient counters."""
    return [
        t
        for i in range(rounds)
        for t in _solve(task, f"plan-{3 + i}", quote=(i == 0), down_budget_tl=None)
    ]


def _paths() -> list[LoopPath]:
    conflict, plain = _task("conflict"), _task("plain")
    settled = _solve(conflict, "plan-4", quote=False, relaxed=list(conflict.expected.relaxed))
    twice = _solve(plain, "plan-3") + _solve(plain, "plan-4", quote=False)
    nothing: list[Turn] = [[("report_plan", {"plan_id": None})]]
    unmade: list[Turn] = [[("report_plan", {"plan_id": "plan-9"})]]
    good, bad = proposal_of(plain, "quote-2"), proposal_of(plain, "quote-2")
    segments = bad["segments"]
    assert isinstance(segments, list) and isinstance(segments[0], dict)
    segments[0] |= {"down_payment_tl": "0", "months": 7}
    proposed: list[Turn] = [
        [("price_quote", {"pathway_id": "pathway-1"}), ("plan_propose", bad)],
        [("report_plan", {"plan_id": "plan-3"})],
        [("plan_propose", good)],
        [("report_plan", {"plan_id": "plan-4"})],
    ]
    one = frozenset({"plan-3"})
    plan: ChainStep = ("plan", None, None)
    comply: ChainStep = ("comply", None, None)
    third = _solve(plain, "plan-5", quote=False)
    solved = _solve(plain, "plan-3")
    one_reply: list[Turn] = [solved[0][:1], [solved[0][1], *solved[1]]]
    relaxed = _solve(conflict, "plan-3", relaxed=list(conflict.expected.relaxed))
    breaking = _solve(conflict, "plan-4", quote=False, down_budget_tl=None)
    intake_offer_planner: list[Turn] = [
        relaxed[0],
        breaking[0],
        [("report_plan", {"plan_id": "plan-4"})],
        [("report_plan", {"plan_id": "plan-3"})],
    ]
    counters_then_settled = _counters(conflict, 4) + _solve(
        conflict, "plan-7", quote=False, relaxed=list(conflict.expected.relaxed)
    )
    question: list[Turn] = [
        [
            (
                "patient_ask",
                {"question": "Ne zaman?", "about": "finish_by_day", "offer_plan_id": None},
            )
        ]
    ]
    return [
        LoopPath(
            "counter",
            conflict,
            {PLANNER: _counters(conflict, 1) + settled},
            ["rejected", "accepted"],
        ),
        LoopPath("four counters", conflict, {PLANNER: _counters(conflict, 4)}, ["rejected"] * 4),
        LoopPath("violations", plain, {PLANNER: twice}, ["violations", "accepted"], bad=one),
        LoopPath(
            "same violations twice",
            plain,
            {PLANNER: twice},
            ["violations", "violations"],
            bad=frozenset({"plan-3", "plan-4"}),
        ),
        LoopPath(
            "no plan",
            plain,
            {PLANNER: nothing + _solve(plain, "plan-3")},
            ["infeasible", "accepted"],
        ),
        LoopPath(
            "a plan never made",
            plain,
            {PLANNER: unmade + _solve(plain, "plan-3")},
            ["infeasible", "accepted"],
        ),
        LoopPath(
            "a question naming no plan",
            plain,
            {PLANNER: question + _solve(plain, "plan-3")},
            ["accepted"],
        ),
        LoopPath(
            "single pass", conflict, {PLANNER: _counters(conflict, 1)}, ["rejected"], feedback=False
        ),
        LoopPath(
            "single pass, violations",
            plain,
            {PLANNER: _solve(plain, "plan-3")},
            ["violations"],
            feedback=False,
            bad=one,
        ),
        LoopPath(
            "without the solver",
            plain,
            {PLANNER_PROPOSE: proposed},
            ["violations", "accepted"],
            solver=False,
        ),
        # Graphs the Orchestrator may emit, as found in the test traces or allowed by the schema.
        LoopPath(
            "the graph skips its plan step, so comply plans",
            plain,
            {PLANNER: solved},
            ["accepted"],
            graph=_chain(("plan", None, "credit_eligible"), comply),
        ),
        LoopPath(
            "the graph plans twice before comply",
            plain,
            {PLANNER: twice},
            [None, "accepted"],
            graph=_chain(plan, plan, comply),
        ),
        LoopPath(
            "the graph checks again after the same violations twice",
            plain,
            {PLANNER: twice + third},
            ["violations", "violations", "accepted"],
            bad=frozenset({"plan-3", "plan-4"}),
            graph=_chain(plan, comply, comply),
        ),
        LoopPath(
            "the graph plans again after four counters",
            conflict,
            {PLANNER: counters_then_settled},
            ["rejected"] * 4,
            graph=_chain(plan, comply, ("plan", "rejected", None), comply),
        ),
        LoopPath("one reply makes and reports the plan", plain, {PLANNER: one_reply}, ["accepted"]),
        LoopPath(
            "a no-plan round, then a second plan step",
            plain,
            {PLANNER: nothing + solved},
            ["infeasible", "accepted"],
            graph=_chain(plan, plan, comply),
            logged=False,
        ),
        LoopPath(
            "a no-plan round whose comply step is skipped",
            plain,
            {PLANNER: nothing},
            ["infeasible"],
            graph=_chain(plan, ("comply", None, "infeasible")),
            logged=False,
        ),
        LoopPath(
            "two no-plan rounds, then comply",
            plain,
            {PLANNER: nothing + nothing + solved},
            ["infeasible", "infeasible", "accepted"],
            graph=_chain(plan, plan, comply),
            logged=False,
        ),
        LoopPath(
            "Intake offers a plan between plan and comply",
            conflict,
            {PLANNER: intake_offer_planner},
            ["rejected", "accepted"],
            graph=_chain(plan, ("ask", None, None), comply),
            ask=[
                [("patient_ask", {"question": "Does it suit you?", "offer_plan_id": "plan-3"})],
                _intake(conflict)[1],
            ],
        ),
    ]


@pytest.mark.parametrize("path", _paths(), ids=lambda path: path.name)
def test_each_path_of_the_loop_reads_as_the_revision_log(path: LoopPath) -> None:
    states: list[CaseRun] = []

    def graph(run: CaseRun) -> TaskGraph:
        states.append(run)
        return path.graph

    agent = MultiAgent(graph=graph, feedback=path.feedback, solver=path.solver)
    llm = RoleScript(
        {
            INTAKE: _intake(path.task),
            CLINICAL: _clinical(path.task),
            **path.planner,
            EXPLAINER: _explain("Your plan is ready.", "Your plan is ready."),
            **({ASK: path.ask} if path.ask is not None else {}),
        }
    )
    toolbox = (
        Violating(path.task, set(path.bad))
        if path.bad
        else Toolbox(
            WORLD,
            CaseFile(is_adult=path.task.case.is_adult, profile=path.task.case.profile),
            SimulatedPatient(path.task),
            tools=agent.tools,
        )
    )
    session = _session(path.task, llm, toolbox)
    agent.run(path.task.case, session)
    events: list[Event] = [
        Start(row="P", task_id=path.task.case.task_id, run=0, engine=None),
        *session.events,
        End(stop="submitted", outcome=session.toolbox.outcome, questions=0),
    ]
    found, state = task_loop(events), states[0]
    assert [r.signal for r in found.rounds] == path.signals
    assert [r.number for r in found.rounds] == list(range(1, len(path.signals) + 1))
    assert len(found.rounds) == state.rounds
    if path.logged:
        assert [(r.number, r.signal) for r in found.rounds if r.signal in TRIGGERS] == _answered(
            state.memory.revisions
        )


def _answered(log: list[Revision]) -> list[tuple[int, str]]:
    """The dispatcher's log less the entries that start or end no Planner round: those of round
    0, and any after the first of a round."""
    first: dict[int, str] = {}
    for v in log:
        if v.round > 0:
            first.setdefault(v.round, v.trigger)
    return sorted(first.items())


def test_the_log_entries_left_out_are_the_ones_the_dispatcher_logs_without_a_round() -> None:
    log = [
        Revision(round=0, trigger="infeasible", detail="no plan"),
        Revision(round=1, trigger="violations", detail="X"),
        Revision(round=1, trigger="infeasible", detail="no plan"),
    ]
    assert _answered(log) == [(1, "violations")]


def _emitted(steps: list[JsonValue]) -> list[Event]:
    llm = RoleScript({ORCHESTRATOR: [[("emit_graph", {"steps": steps, "reason": "-"})]]})
    request = LLMRequest(
        system=ORCHESTRATOR,
        messages=(Message(role="user", text="{}"),),
        tools=(),
        max_output_tokens=100,
    )
    return [
        Start(row="P", task_id="t", run=0, engine=None),
        LLMStep(response=llm.complete(request)),
        End(stop="gave_up", outcome=None, questions=0),
    ]


def _tool(name: str, arguments: JsonObject, result: JsonObject) -> ToolStep:
    """A call the dispatcher made: no agent's reply names its ID."""
    return ToolStep(
        event=ToolEvent(
            call_id=f"dispatcher-{name}",
            name=name,
            arguments=arguments,
            result=result,
            is_error=False,
            seconds=0.0,
        )
    )


def test_a_rounds_first_signal_stands_when_the_plan_is_checked_again() -> None:
    """As a graph with a second comply step would do: the plan is checked and offered again."""
    llm = RoleScript({PLANNER: [[("report_plan", {"plan_id": "plan-3"})]]})
    request = LLMRequest(
        system=PLANNER,
        messages=(Message(role="user", text="{}"),),
        tools=(),
        max_output_tokens=100,
    )
    events: list[Event] = [
        Start(row="P", task_id="t", run=0, engine=None),
        _tool("plan_solve", {"quote_id": "quote-2"}, {"plan_id": "plan-3"}),
        LLMStep(response=llm.complete(request)),
        _tool("rules_check", {"plan_id": "plan-3"}, {"violations": [{"code": "MONTHLY_CAP"}]}),
        _tool("rules_check", {"plan_id": "plan-3"}, {"violations": []}),
        _tool("patient_ask", {"offer_plan_id": "plan-3"}, {"decision": "accept"}),
        End(stop="gave_up", outcome=None, questions=0),
    ]
    assert [r.signal for r in task_loop(events).rounds] == ["violations"]


def _steps(ask: str, when: str | None) -> list[JsonValue]:
    return [
        {"id": "intake", "type": "intake", "after": []},
        {"id": ask, "type": "ask", "after": ["intake"], "when": when},
        {"id": "credit", "type": "credit", "after": [ask]},
        {"id": "plan", "type": "plan", "after": ["credit"]},
        {"id": "comply", "type": "comply", "after": ["plan"]},
        {"id": "explain", "type": "explain", "after": ["comply"]},
    ]


def test_an_emitted_graph_is_its_step_types_whatever_the_model_named_them() -> None:
    first = task_loop(_emitted(_steps("ask", "slots_missing"))).graph
    renamed = task_loop(_emitted(_steps("ask_patient", "slots_missing"))).graph
    always = task_loop(_emitted(_steps("ask", None))).graph
    assert first is not None and first == renamed
    assert always is not None and always != first
    assert task_loop(_emitted(_steps("ask", "slots_missing")[1:])).graph is None


def _loop(*signals: Signal | None) -> TaskLoop:
    return TaskLoop(
        rounds=tuple(Round(number=k + 1, signal=s) for k, s in enumerate(signals)), graph=None
    )


def test_a_rows_loop_counts_revisions_and_unanswered_signals_apart() -> None:
    loops = [
        _loop(),
        _loop("accepted"),
        _loop("rejected", "infeasible", "accepted"),
        _loop("violations", "rejected"),
        _loop("rejected", None),
    ]
    scores = [score_of(str(k), success=k < 3) for k in range(5)]
    found = loop_of(scores, loops)
    assert found is not None
    assert found.rounds == {0: 1, 1: 1, 2: 2, 3: 1, 4: 0}
    assert found.solved == {0: 1, 1: 1, 2: 0, 3: 1, 4: 0}
    assert found.revisions == {"infeasible": 1, "violations": 1, "rejected": 2}
    assert found.unanswered == {"infeasible": 0, "violations": 0, "rejected": 1}
    assert found.unprompted == 0
    assert found.graphs is None and found.distinct_graphs is None
    assert loop_of(scores, [_loop() for _ in scores]) is None


def test_a_round_with_no_signal_before_it_is_unprompted_not_a_revision() -> None:
    found = loop_of(
        [score_of("a"), score_of("b")], [_loop(None, "accepted"), _loop("accepted", "rejected")]
    )
    assert found is not None
    assert found.unprompted == 2
    assert found.revisions == {"infeasible": 0, "violations": 0, "rejected": 0}
    assert found.unanswered == {"infeasible": 0, "violations": 0, "rejected": 1}


def test_distinct_graphs_are_counted_per_vertical() -> None:
    a = task_loop(_emitted(_steps("ask", "slots_missing"))).graph
    b = task_loop(_emitted(_steps("ask", None))).graph
    loops = [TaskLoop(rounds=(Round(number=1, signal="accepted"),), graph=g) for g in (a, a, b, b)]
    verticals = ("dental", "dental", "dental", "psychology")
    scores = [score_of(str(k), vertical=v) for k, v in enumerate(verticals)]
    found = loop_of(scores, loops)
    assert found is not None
    assert found.graphs == {"dental": 2, "psychology": 1} and found.distinct_graphs == 2
