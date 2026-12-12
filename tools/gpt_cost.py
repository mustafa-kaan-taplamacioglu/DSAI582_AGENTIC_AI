"""GPT-6 Luna's cost from our own data (prereg-models.md, deviation 15).

The frozen OpenAI adapter prices the tokens OpenAI writes to its prompt cache as input, at
$0.10 per million, while OpenAI's page lists cache writes at $0.125 (prereg A14). OpenAI reports
them in each response as `usage.input_tokens_details.cache_write_tokens`, which every trace
keeps. This tool sums the model's ledger and those tokens over every traced call, and writes the
ledger total with the total that prices the cache writes at their list price. Calls with no trace
(the Improver's, and calls of a task a stop interrupted) are in the ledger but not in the
correction, so the corrected total is a lower bound.

Run from the repo root, where the traces are: `uv run python tools/gpt_cost.py`."""

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel, ConfigDict, ValidationError

ENGINE = "gpt-6-luna"
INPUT_PRICE = Decimal("0.10")
CACHE_WRITE_PRICE = Decimal("0.125")
"""US dollars per million tokens, from OpenAI's page as prereg-models.md (A14) records it."""
PLACES = Decimal("0.0001")


class _Line(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")


class _Spend(_Line):
    cost_usd: Decimal


class _Kind(_Line):
    kind: str


class _Details(_Line):
    cache_write_tokens: int


class _Usage(_Line):
    input_tokens_details: _Details


class _Raw(_Line):
    usage: _Usage


class _Response(_Line):
    raw_response: _Raw


class _Call(_Line):
    response: _Response


def ledger(path: Path) -> tuple[Decimal, int]:
    """The ledger's total in US dollars, and its number of records."""
    costs = [_Spend.model_validate_json(line).cost_usd for line in path.read_text().splitlines()]
    return sum(costs, Decimal(0)), len(costs)


def cache_writes(models: Path) -> tuple[int, int]:
    """The cache-write tokens OpenAI reported over every traced LLM call, and the calls."""
    tokens = calls = 0
    for trace in sorted(models.rglob("traces/*.jsonl")):
        for number, line in enumerate(trace.read_text().splitlines(), start=1):
            if _Kind.model_validate_json(line).kind != "llm":
                continue
            try:
                call = _Call.model_validate_json(line)
            except ValidationError as error:
                raise ValueError(f"{trace}:{number}: no cache-write count: {error}") from error
            tokens += call.response.raw_response.usage.input_tokens_details.cache_write_tokens
            calls += 1
    return tokens, calls


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--models", default=f"runs/models/{ENGINE}")
    parser.add_argument("--ledger", default=f"runs/spend/models-{ENGINE}.jsonl")
    parser.add_argument("--out", default=f"runs/results/models/{ENGINE}/cost.json")
    args = parser.parse_args(argv)
    source = Path(args.ledger)
    if not source.is_file():
        print(f"refused: no ledger at {source}", file=sys.stderr)
        return 2
    try:
        spent, records = ledger(source)
        tokens, calls = cache_writes(Path(args.models))
    except ValueError as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    billed = spent + tokens * (CACHE_WRITE_PRICE - INPUT_PRICE) / Decimal(1_000_000)
    found = {
        "engine": ENGINE,
        "ledger_usd": str(spent.quantize(PLACES)),
        "ledger_calls": records,
        "traced_calls": calls,
        "cache_write_tokens": tokens,
        "input_price_per_million": str(INPUT_PRICE),
        "cache_write_price_per_million": str(CACHE_WRITE_PRICE),
        "billed_usd": str(billed.quantize(PLACES)),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(found, indent=2) + "\n")
    print(f"wrote {out}: ledger ${found['ledger_usd']}, with cache writes ${found['billed_usd']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
