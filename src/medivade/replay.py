"""A trace read back for the replay viewer (AS-7): who did what, the task graph, the feedback
loop and the decision, from the trace alone. Nothing is run again: no model, no tool.

An LLM step belongs to the agent its system prompt names ("You are the Planner agent..."); in
S and NoTools that is the one agent of the row. A tool call belongs to the agent whose reply
made it, and a call no reply made was made by code: Credit, Compliance, or the dispatcher.
The graph is the one the orchestrator emitted that passed the schema (it stops at the first);
P - plan always runs `FIXED`. Which of its steps ran is what the dispatcher recorded; a trace
written before those records existed only lets it be inferred from the agents and tools at
work, and says so.
"""

import json
import re
from decimal import Decimal
from pathlib import Path
from typing import Literal

from pydantic import Field, JsonValue, ValidationError

from medivade.agents.graph import FIXED, StepType, TaskGraph
from medivade.domain.base import Frozen
from medivade.evaluation.scoring import Score
from medivade.llm.types import JsonObject
from medivade.trace import End, Event, GraphStep, LLMStep, Start, ToolStep, read_trace

AGENTS = ("Orchestrator", "Intake", "Clinical", "Planner", "Explainer")
CODE = {"credit_assess": "Credit", "rules_check": "Compliance"}
PLAN_TOOLS = ("plan_solve", "plan_propose")

type SignalKind = Literal[
    "question", "core", "plan", "violations", "compliant", "accept", "counter", "reject"
]
DECISIONS: dict[str, SignalKind] = {"accept": "accept", "counter": "counter", "reject": "reject"}


class Call(Frozen):
    name: str
    arguments: JsonObject


class Turn(Frozen):
    """One line of the timeline: an agent's reply, or a tool call with its result."""

    index: int
    actor: str
    by_code: bool
    kind: Literal["llm", "tool"]
    text: str = ""
    calls: tuple[Call, ...] = ()
    """For a reply: the tool and report calls it made."""
    tool: str = ""
    arguments: JsonObject = Field(default_factory=dict)
    result: JsonObject = Field(default_factory=dict)
    is_error: bool = False


class Signal(Frozen):
    """One event of the feedback loop, in the order it happened."""

    kind: SignalKind
    plan_id: str | None = None
    detail: str


class Candidate(Frozen):
    """A plan the Planner made, and what came back about it."""

    plan_id: str
    tool: str
    relaxed: tuple[str, ...]
    peak_monthly: str
    down_payment: str
    cost_of_credit: str
    violations: tuple[str, ...] | None = None
    """None when the plan was never checked."""
    decision: str | None = None
    reply: str | None = None


class Replay(Frozen):
    row: str
    task_id: str
    run: int
    graph: TaskGraph | None
    graph_source: Literal["orchestrator", "fixed", "none"]
    rejected_graphs: tuple[str, ...]
    ran: frozenset[str]
    """The IDs of the graph's steps that ran."""
    ran_source: Literal["recorded", "inferred", "none"]
    """Recorded by the dispatcher, or inferred from an older trace; none without a graph."""
    turns: tuple[Turn, ...]
    signals: tuple[Signal, ...]
    plans: tuple[Candidate, ...]
    end: End
    llm_calls: int
    tool_calls: int
    cost_usd: str


def _system_text(request: JsonObject) -> str:
    """The system prompt of a recorded wire request (spec AN-1): Anthropic's `system`, the
    Responses API's `instructions`, or a chat request's first message with the system role."""
    system = request.get("system")
    if isinstance(system, str):
        return system
    if isinstance(system, list):
        return " ".join(str(block.get("text", "")) for block in system if isinstance(block, dict))
    instructions = request.get("instructions")
    if isinstance(instructions, str):
        return instructions
    messages = request.get("messages")
    if isinstance(messages, list) and messages:
        first = messages[0]
        if isinstance(first, dict) and first.get("role") == "system":
            content = first.get("content")
            if isinstance(content, str):
                return content
    return ""


def _actor(step: LLMStep, row: str) -> str:
    found = re.match(r"You are the (\w+)", _system_text(step.response.request))
    name = found.group(1) if found else ""
    return name if name in AGENTS else row


def _texts(value: JsonValue) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def _list(value: JsonValue) -> list[JsonValue]:
    return value if isinstance(value, list) else []


def _strings(value: JsonValue) -> tuple[str, ...]:
    return tuple(str(v) for v in _list(value))


def _graph(steps: list[tuple[str, LLMStep]], row: str) -> tuple[TaskGraph | None, list[str]]:
    accepted: TaskGraph | None = None
    rejected: list[str] = []
    for actor, step in steps:
        if actor != "Orchestrator":
            continue
        for call in step.response.message.tool_calls:
            if call.name != "emit_graph":
                continue
            try:
                accepted = TaskGraph.model_validate(call.arguments)
            except ValidationError as error:
                rejected.append("; ".join(str(e["msg"]) for e in error.errors()))
    if accepted is None and row == "P-plan":
        return FIXED, rejected
    return accepted, rejected


def _inferred(turns: list[Turn], end: End) -> frozenset[StepType]:
    """For a trace without step records: the step types its agents and tools show at work."""
    ran: set[StepType] = set()
    agents: dict[str, StepType] = {
        "Intake": "intake",
        "Clinical": "clinical",
        "Planner": "plan",
        "Explainer": "explain",
    }
    for turn in turns:
        if turn.kind == "llm" and turn.actor in agents:
            ran.add(agents[turn.actor])
        if turn.kind == "tool" and turn.tool == "credit_assess":
            ran.add("credit")
        if turn.kind == "tool" and turn.tool == "rules_check":
            ran.add("comply")
        if turn.tool == "patient_ask" and turn.actor == "Intake" and "about" in turn.arguments:
            ran.add("ask")
    if end.outcome is not None and end.outcome.action in ("escalate", "decline"):
        ran.add(end.outcome.action)
    return frozenset(ran)


def _signals(turns: list[Turn]) -> list[Signal]:
    found: list[Signal] = []
    for turn in turns:
        if turn.kind != "tool" or turn.is_error:
            continue
        args, result = turn.arguments, turn.result
        plan_id = result.get("plan_id") or args.get("plan_id") or args.get("offer_plan_id")
        pid = str(plan_id) if plan_id is not None else None
        if turn.tool == "patient_ask" and "about" in args:
            asked, answer = _texts(args.get("question")), _texts(result.get("answer"))
            found.append(Signal(kind="question", detail=f"{args['about']}: {asked} → {answer}"))
        elif turn.tool in PLAN_TOOLS and result.get("infeasible") is True:
            found.append(Signal(kind="core", detail=", ".join(_strings(result.get("core")))))
        elif turn.tool in PLAN_TOOLS:
            relaxed = ", ".join(_strings(args.get("relaxed"))) or "nothing"
            detail = (
                f"peak {_texts(result.get('peak_monthly'))} a month, down "
                f"{_texts(result.get('down_payment'))}, relaxed {relaxed}"
            )
            found.append(Signal(kind="plan", plan_id=pid, detail=detail))
        elif turn.tool == "rules_check":
            codes = [
                str(v.get("code")) for v in _list(result.get("violations")) if isinstance(v, dict)
            ]
            kind: SignalKind = "violations" if codes else "compliant"
            found.append(Signal(kind=kind, plan_id=pid, detail=", ".join(codes) or "no violation"))
        elif turn.tool == "patient_ask" and "offer_plan_id" in args:
            decided = DECISIONS.get(str(result.get("decision")))
            if decided is not None:
                found.append(Signal(kind=decided, plan_id=pid, detail=_texts(result.get("reply"))))
    return found


def _plans(turns: list[Turn]) -> list[Candidate]:
    made: dict[str, Candidate] = {}
    for turn in turns:
        if turn.kind != "tool" or turn.is_error:
            continue
        result, args = turn.result, turn.arguments
        if turn.tool in PLAN_TOOLS and "plan_id" in result:
            plan_id = str(result["plan_id"])
            made[plan_id] = Candidate(
                plan_id=plan_id,
                tool=turn.tool,
                relaxed=_strings(args.get("relaxed")),
                peak_monthly=_texts(result.get("peak_monthly")),
                down_payment=_texts(result.get("down_payment")),
                cost_of_credit=_texts(result.get("total_cost_of_credit")),
            )
        elif turn.tool == "rules_check" and str(args.get("plan_id")) in made:
            plan_id = str(args.get("plan_id"))
            codes = tuple(
                str(v.get("code")) for v in _list(result.get("violations")) if isinstance(v, dict)
            )
            made[plan_id] = made[plan_id].model_copy(update={"violations": codes})
        elif turn.tool == "patient_ask" and str(args.get("offer_plan_id")) in made:
            plan_id = str(args.get("offer_plan_id"))
            made[plan_id] = made[plan_id].model_copy(
                update={
                    "decision": _texts(result.get("decision")),
                    "reply": _texts(result.get("reply")),
                }
            )
    return list(made.values())


def _turns(events: list[Event], row: str) -> tuple[list[Turn], list[tuple[str, LLMStep]]]:
    turns: list[Turn] = []
    replies: list[tuple[str, LLMStep]] = []
    callers: dict[str, str] = {}
    for event in events:
        if isinstance(event, LLMStep):
            actor = _actor(event, row)
            replies.append((actor, event))
            message = event.response.message
            for call in message.tool_calls:
                callers[call.id] = actor
            turns.append(
                Turn(
                    index=len(turns) + 1,
                    actor=actor,
                    by_code=False,
                    kind="llm",
                    text=message.text,
                    calls=tuple(
                        Call(name=c.name, arguments=c.arguments) for c in message.tool_calls
                    ),
                )
            )
        elif isinstance(event, ToolStep):
            tool = event.event
            caller = callers.get(tool.call_id)
            code = row if row in ("R", "R-gold") else CODE.get(tool.name, "Dispatcher")
            turns.append(
                Turn(
                    index=len(turns) + 1,
                    actor=caller or code,
                    by_code=caller is None,
                    kind="tool",
                    tool=tool.name,
                    arguments=tool.arguments,
                    result=tool.result,
                    is_error=tool.is_error,
                )
            )
    return turns, replies


def replay(events: list[Event]) -> Replay:
    start, end = events[0], events[-1]
    if not isinstance(start, Start) or not isinstance(end, End):
        raise ValueError("a trace starts with start and ends with end")
    turns, replies = _turns(events, start.row)
    graph, rejected = _graph(replies, start.row)
    source: Literal["orchestrator", "fixed", "none"] = (
        "none" if graph is None else "fixed" if graph is FIXED else "orchestrator"
    )
    records = [e for e in events if isinstance(e, GraphStep)]
    ran_source: Literal["recorded", "inferred", "none"]
    if graph is None:
        ran, ran_source = frozenset[str](), "none"
    elif records:
        ran, ran_source = frozenset(r.id for r in records if r.ran), "recorded"
    else:
        types = _inferred(turns, end)
        ran = frozenset(step.id for step in graph.steps if step.type in types)
        ran_source = "inferred"
    cost = sum((step.response.cost_usd for _, step in replies), start=Decimal(0))
    return Replay(
        row=start.row,
        task_id=start.task_id,
        run=start.run,
        graph=graph,
        graph_source=source,
        rejected_graphs=tuple(rejected),
        ran=ran,
        ran_source=ran_source,
        turns=tuple(turns),
        signals=tuple(_signals(turns)),
        plans=tuple(_plans(turns)),
        end=end,
        llm_calls=len(replies),
        tool_calls=sum(1 for t in turns if t.kind == "tool"),
        cost_usd=f"{cost:.4f}",
    )


def read_replay(path: Path) -> Replay:
    return replay(read_trace(path))


def load_scores(run_dir: Path) -> dict[tuple[str, int], Score]:
    """The run's scores by (task, repeat), when `medivade score` has written them."""
    path = run_dir / "scores.jsonl"
    if not path.exists():
        return {}
    scores = [Score.model_validate_json(line) for line in path.read_text().splitlines() if line]
    return {(s.task_id, s.run): s for s in scores}


def _quoted(*lines: str) -> str:
    """A DOT string of model-written lines. A backslash or a double quote is replaced, not
    escaped, so no escape reaches Graphviz's parser; lines join with DOT's line break."""
    return '"' + "\\n".join(line.replace("\\", "/").replace('"', "'") for line in lines) + '"'


def graph_dot(graph: TaskGraph, ran: frozenset[str]) -> str:
    """The graph in Graphviz DOT: a step that ran, by its ID, is filled."""
    lines = [
        "digraph G {",
        "  rankdir=LR;",
        '  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=11];',
    ]
    for step in graph.steps:
        condition = (
            [f"when {step.when}"] if step.when else [f"unless {step.unless}"] if step.unless else []
        )
        fill = "#cfe8d5" if step.id in ran else "#eeeeee"
        label = _quoted(step.id, f"({step.type})", *condition)
        lines.append(f'  {_quoted(step.id)} [label={label}, fillcolor="{fill}"];')
        lines.extend(f"  {_quoted(before)} -> {_quoted(step.id)};" for before in step.after)
    lines.append("}")
    return "\n".join(lines)
