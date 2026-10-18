"""A role-scripted LLM and the scripts that drive P's agents in tests (no API call)."""

import json
import time
from decimal import Decimal
from pathlib import Path

from medivade.groundtruth import Task, load_tasks
from medivade.llm.adapters import ADAPTERS
from medivade.llm.engines import load_engines
from medivade.llm.types import JsonObject, LLMRequest, LLMResponse, Message, ToolCall, Usage
from medivade.runner import SimulatedPatient
from medivade.session import Session
from medivade.tools.toolbox import CaseFile, PlanArgs, Toolbox
from medivade.trace import ToolStep
from medivade.world import load_world

REPO = Path(__file__).resolve().parents[2]
WORLD = load_world(REPO / "data")
ENGINE = load_engines(REPO / "engines.toml")["haiku-5-5"]
DEV = load_tasks(REPO / "data" / "tasks" / "dev.jsonl")

type Turn = list[tuple[str, JsonObject]]


class RoleScript:
    """Answers each agent from its own queue, picked by the agent's system prompt."""

    def __init__(self, turns: dict[str, list[Turn]], delay: dict[str, float] | None = None) -> None:
        self._turns = {role: list(queue) for role, queue in turns.items()}
        self._delay = delay or {}
        self.requests: list[LLMRequest] = []

    def complete(self, request: LLMRequest) -> LLMResponse:
        self.requests.append(request)
        role = next(r for r in self._turns if request.system.startswith(r[:40]))
        time.sleep(self._delay.get(role, 0.0))
        turn = self._turns[role].pop(0)
        calls = tuple(
            ToolCall(id=f"{role[:8]}-{len(self.requests)}-{i}", name=name, arguments=args)
            for i, (name, args) in enumerate(turn)
        )
        return LLMResponse(
            engine=ENGINE.name,
            provider=ENGINE.provider,
            model_id=ENGINE.model_id,
            served_by=None,
            message=Message(role="assistant", tool_calls=calls),
            stop_reason="tool_use",
            raw_stop_reason="scripted",
            usage=Usage(input_tokens=10, output_tokens=5),
            cost_usd=Decimal("0"),
            reported_cost_usd=None,
            estimated_input_tokens=10,
            latency_s=0.0,
            attempts=1,
            request=ADAPTERS[ENGINE.adapter].build_request(ENGINE, request),
            raw_response={},
        )


def _task(kind: str) -> Task:
    return next(t for t in DEV if t.kind == kind)


def _intake(task: Task) -> list[Turn]:
    p = task.truth.preferences
    report: JsonObject = {
        "template_ids": list(task.truth.template_ids),
        "choices": dict(task.truth.choices),
        "monthly_budget_tl": None
        if p.monthly_budget_kurus is None
        else p.monthly_budget_kurus / 100,
        "down_budget_tl": None if p.down_budget_kurus is None else p.down_budget_kurus / 100,
        "avoid_product": p.avoid_product,
        "finish_by_day": p.finish_by_day,
        "due_day_of_month": task.truth.due_day_of_month,
    }
    return [
        [("catalog_search", {"text_tr": "x"})],
        [("report_intake", json.loads(json.dumps(report)))],
    ]


def _clinical(task: Task) -> list[Turn]:
    build: JsonObject = {
        "template_ids": list(task.truth.template_ids),
        "health_flags": list(task.truth.health_flags),
        "choices": dict(task.truth.choices),
    }
    return [[("pathway_build", build)], [("report_clinical", {"pathway_id": "pathway-1"})]]


def _solve(task: Task, plan_id: str, quote: bool = True, **extra: object) -> list[Turn]:
    p = task.truth.preferences
    args = json.loads(
        json.dumps(
            {
                "quote_id": "quote-2",
                "due_day_of_month": task.truth.due_day_of_month,
                "monthly_budget_tl": None
                if p.monthly_budget_kurus is None
                else p.monthly_budget_kurus / 100,
                "down_budget_tl": None
                if p.down_budget_kurus is None
                else p.down_budget_kurus / 100,
                "avoid_product": p.avoid_product,
                "finish_by_day": p.finish_by_day,
            }
            | extra
        )
    )
    first: Turn = [("price_quote", {"pathway_id": "pathway-1"})] if quote else []
    return [[*first, ("plan_solve", args)], [("report_plan", {"plan_id": plan_id})]]


def _explain(*texts: str) -> list[Turn]:
    return [[("report_explanation", {"explanation_tr": text})] for text in texts]


def _session(task: Task, llm: RoleScript, toolbox: Toolbox | None = None) -> Session:
    box = toolbox or Toolbox(
        WORLD,
        CaseFile(is_adult=task.case.is_adult, profile=task.case.profile),
        SimulatedPatient(task),
    )
    return Session(box, llm)


def _tools(session: Session) -> list[str]:
    return [e.event.name for e in session.events if isinstance(e, ToolStep)]


class Violating(Toolbox):
    """rules.check reports a violation on every plan whose ID is in `bad`."""

    def __init__(self, task: Task, bad: set[str]) -> None:
        super().__init__(
            WORLD,
            CaseFile(is_adult=task.case.is_adult, profile=task.case.profile),
            SimulatedPatient(task),
        )
        self.bad = bad

    def rules_check(self, args: PlanArgs) -> JsonObject:
        if args.plan_id in self.bad:
            return {
                "plan_id": args.plan_id,
                "violations": [{"code": "MONTHLY_CAP", "rule": "r", "detail": "d"}],
            }
        return super().rules_check(args)
