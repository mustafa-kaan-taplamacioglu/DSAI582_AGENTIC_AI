"""IM-1 and A7: the Improver runs on its system's engine, client, budget and ledger, with two
tools; a round ends at finish, at the call cap, or with no edit when a request is too large."""

import json
import shutil
from datetime import date
from decimal import Decimal
from pathlib import Path

from support.llm import FakeTransport, engine

from medivade.improve.agent import MAX_CALLS, MAX_OUTPUT_TOKENS, round_message, run_round
from medivade.improve.files import Workspace, baseline_sizes, editable
from medivade.instructions import EVAL_V2
from medivade.llm.budget import BudgetConfig, BudgetGuard
from medivade.llm.client import LLMClient
from medivade.llm.errors import RequestTooLarge
from medivade.llm.types import JsonObject, LLMRequest, LLMResponse, Message, ToolCall, Usage

PLANNER = (EVAL_V2 / "p" / "planner.md").read_text()
EDIT = PLANNER + "\nWhen a stated budget conflicts, ask which preference matters least first."
type Turn = list[tuple[str, JsonObject]] | str | Exception


def workspace(tmp_path: Path) -> Workspace:
    folder = tmp_path / "candidate"
    shutil.copytree(EVAL_V2 / "p", folder)
    return Workspace(folder, editable("p"), baseline_sizes("p"))


def chat_reply(name: str, arguments: JsonObject) -> JsonObject:
    function: JsonObject = {"name": name, "arguments": json.dumps(arguments)}
    call: JsonObject = {"id": f"c-{name}", "type": "function", "function": function}
    message: JsonObject = {"role": "assistant", "content": None, "tool_calls": [call]}
    choice: JsonObject = {"finish_reason": "tool_calls", "message": message}
    usage: JsonObject = {"prompt_tokens": 900, "completion_tokens": 300}
    return {"model": "vendor/model", "provider": "Vendor", "choices": [choice], "usage": usage}


def test_every_call_goes_through_the_engines_client_and_ledger(tmp_path: Path) -> None:
    config = BudgetConfig(
        name="t",
        approved_by="Kaan",
        approved_on=date(2026, 12, 8),
        total_usd=Decimal("5"),
        providers={"openrouter": Decimal("5")},
        ledger="spend.jsonl",
    )
    guard = BudgetGuard(config, tmp_path / "spend.jsonl")
    transport = FakeTransport(
        [
            chat_reply("write_file", {"name": "planner.md", "text": EDIT}),
            chat_reply("finish", {"summary": "The Planner asks before softening a budget."}),
        ]
    )
    space = workspace(tmp_path)
    found = run_round(LLMClient(engine(), transport, guard), "You are the Improver.", "go", space)
    assert (found.stop, found.written, found.calls) == ("finished", "planner.md", 2)
    assert (space.folder / "planner.md").read_text() == EDIT
    assert [(r.engine, r.provider) for r in guard.records()] == [("test-engine", "openrouter")] * 2
    assert found.cost_usd == guard.spent_usd() > 0
    assert all(payload["max_tokens"] == MAX_OUTPUT_TOKENS for _, payload in transport.sent)
    sent = transport.sent[0][1]["tools"]
    assert isinstance(sent, list)
    names = set()
    for spec in sent:
        assert isinstance(spec, dict) and isinstance(spec["function"], dict)
        names.add(spec["function"]["name"])
    assert names == {"write_file", "finish"}


class Scripted:
    """A model that answers each request from a list: tool calls, plain text, or an error."""

    def __init__(self, turns: list[Turn]) -> None:
        self.turns = turns
        self.requests: list[LLMRequest] = []

    def complete(self, request: LLMRequest) -> LLMResponse:
        self.requests.append(request)
        turn = self.turns.pop(0) if self.turns else "thinking"
        if isinstance(turn, Exception):
            raise turn
        calls: tuple[ToolCall, ...] = ()
        if not isinstance(turn, str):
            n = len(self.requests)
            calls = tuple(
                ToolCall(id=f"c{n}-{i}", name=name, arguments=args)
                for i, (name, args) in enumerate(turn)
            )
        text = turn if isinstance(turn, str) else ""
        return LLMResponse(
            engine="e",
            provider="p",
            model_id="m",
            served_by=None,
            message=Message(role="assistant", text=text, tool_calls=calls),
            stop_reason="tool_use" if calls else "end",
            raw_stop_reason="",
            usage=Usage(input_tokens=10, output_tokens=5),
            cost_usd=Decimal("0.001"),
            reported_cost_usd=None,
            estimated_input_tokens=10,
            latency_s=0.0,
            attempts=1,
            request={},
            raw_response={},
        )


def test_a_request_past_the_ceiling_ends_the_round_with_no_edit(tmp_path: Path) -> None:
    write: Turn = [("write_file", {"name": "planner.md", "text": EDIT})]
    model = Scripted([write, RequestTooLarge(13_000, 12_384)])
    found = run_round(model, "s", "u", workspace(tmp_path))
    assert (found.stop, found.written) == ("too_large", None)


def test_a_round_that_never_finishes_stops_at_the_call_cap(tmp_path: Path) -> None:
    model = Scripted([])
    found = run_round(model, "s", "u", workspace(tmp_path))
    assert (found.stop, found.calls, found.written) == ("call_cap", MAX_CALLS, None)
    assert len(model.requests) == MAX_CALLS


def test_a_refusal_goes_back_to_the_model_which_may_try_again(tmp_path: Path) -> None:
    model = Scripted(
        [
            [("write_file", {"name": "planner-single.md", "text": EDIT})],
            [("write_file", {"name": "planner.md", "text": EDIT})],
            [("finish", {"summary": "done"})],
        ]
    )
    found = run_round(model, "s", "u", workspace(tmp_path))
    assert (found.stop, found.written, found.summary) == ("finished", "planner.md", "done")
    assert len(found.refusals) == 1
    second = model.requests[1].messages[-1].tool_results[0].content
    assert second.startswith("refused") and "planner-single.md" in second


def test_the_first_message_shows_the_files_the_digest_and_the_last_three_rounds() -> None:
    log = [f"round {i}" for i in range(1, 6)]
    text = round_message({"planner.md": "P"}, "## Case train-001", log)
    assert "### File planner.md" in text and "## Case train-001" in text
    assert "round 3" in text and "round 5" in text and "round 2" not in text
