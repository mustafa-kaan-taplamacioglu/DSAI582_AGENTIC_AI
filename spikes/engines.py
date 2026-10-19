"""W1 engine spike (plan W1 step 4). Not part of any arm; its prompt is thrown away.

For each engine named on the command line, run one multi-turn tool exchange through
`LLMClient` under budget.spike.toml:

    user asks → model calls `finance_apr` → we return the tool result → model answers

and record what MOD-1 to MOD-3 need: both raw responses as fixtures (keys never appear in
them: keys travel in headers, which are not recorded), plus cost, thinking tokens, latency,
the provider that served the call, and the stop reasons.

Run:  uv run --env-file .env python spikes/engines.py haiku-5-5 gpt-6-luna ...
"""

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

from medivade.finance import annual_cost_rate
from medivade.llm import (
    BudgetGuard,
    LLMClient,
    LLMError,
    LLMRequest,
    LLMResponse,
    Message,
    ToolResult,
    ToolSpec,
    load_engines,
    make_transport,
)
from medivade.llm.secrets import find_key_like

REPO = Path(__file__).resolve().parents[1]
FIXTURES = REPO / "tests" / "fixtures" / "llm"

TOOL = ToolSpec(
    name="finance_apr",
    description=(
        "Computes the annual cost rate. Input: the net amount disbursed (kurus), the monthly "
        "instalment (kurus) and the number of instalments."
    ),
    parameters={
        "type": "object",
        "properties": {
            "net_disbursed_kurus": {"type": "integer"},
            "instalment_kurus": {"type": "integer"},
            "months": {"type": "integer"},
        },
        "required": ["net_disbursed_kurus", "instalment_kurus", "months"],
    },
)
SYSTEM = (
    "You are a payment plan assistant for health services. Never work out numbers yourself; "
    "call the tool for every calculation. Answer in one English sentence."
)
QUESTION = (
    "A 10,000 TL loan, a 50 TL file fee deducted up front, and instalments of 888.49 TL a "
    "month for 12 months. What is the annual cost rate?"
)


def _tool_answer(arguments: dict[str, object]) -> str:
    try:
        net = int(str(arguments["net_disbursed_kurus"]))
        instalment = int(str(arguments["instalment_kurus"]))
        months = int(str(arguments["months"]))
        rate = annual_cost_rate(net, [(m, instalment) for m in range(1, months + 1)])
    except (KeyError, ValueError) as error:
        return json.dumps({"error": str(error)})
    return json.dumps({"apr_percent": str((rate * 100).quantize(Decimal("0.01")))})


def _record(engine: str, turn: int, response: LLMResponse) -> None:
    body = json.dumps(
        {"request": response.request, "response": response.raw_response},
        ensure_ascii=False,
        indent=2,
    )
    leaked = find_key_like(body)
    if leaked:
        raise RuntimeError(f"{engine}: key-like string in fixture {leaked}; not written")
    target = FIXTURES / engine / f"turn{turn}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body + "\n")


def run(engine_name: str, client: LLMClient) -> dict[str, object]:
    first_request = LLMRequest(
        system=SYSTEM,
        messages=(Message(role="user", text=QUESTION),),
        tools=(TOOL,),
        max_output_tokens=512,
    )
    first = client.complete(first_request)
    _record(engine_name, 1, first)
    summary: dict[str, object] = {
        "engine": engine_name,
        "served_by": first.served_by,
        "turn1_stop": first.stop_reason,
        "turn1_tool_calls": [c.name for c in first.message.tool_calls],
        "turn1_thinking_tokens": first.usage.thinking_tokens,
        "turn1_latency_s": round(first.latency_s, 2),
    }
    if not first.message.tool_calls:
        summary["result"] = "no tool call on turn 1"
        summary["cost_usd"] = str(first.cost_usd)
        return summary
    results = tuple(
        ToolResult(call_id=c.id, content=_tool_answer(dict(c.arguments)))
        for c in first.message.tool_calls
    )
    second = client.complete(
        first_request.model_copy(
            update={
                "messages": (
                    *first_request.messages,
                    first.message,
                    Message(role="tool", tool_results=results),
                )
            }
        )
    )
    _record(engine_name, 2, second)
    summary |= {
        "turn2_stop": second.stop_reason,
        "turn2_thinking_tokens": second.usage.thinking_tokens,
        "turn2_latency_s": round(second.latency_s, 2),
        "answer": second.message.text,
        "cost_usd": str(first.cost_usd + second.cost_usd),
        "tokens_in_out": [
            first.usage.input_tokens + second.usage.input_tokens,
            first.usage.output_tokens + second.usage.output_tokens,
        ],
        "result": "ok",
    }
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engines", nargs="+")
    args = parser.parse_args()
    engines = load_engines(REPO / "engines.toml")
    budget = BudgetGuard.from_file(REPO / "budget.spike.toml")
    failed = False
    for name in args.engines:
        engine = engines[name]
        try:
            summary = run(name, LLMClient(engine, make_transport(engine), budget))
        except LLMError as error:
            failed = True
            summary = {"engine": name, "result": f"{type(error).__name__}: {error}"}
        print(json.dumps(summary, ensure_ascii=False))
    print(json.dumps({"spent_usd": str(budget.spent_usd())}))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
