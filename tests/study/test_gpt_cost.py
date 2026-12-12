"""`tools/gpt_cost.py`: GPT-6 Luna's ledger, and the ledger with the cache writes OpenAI reported
priced at their list price (prereg-models.md, deviation 15)."""

import json
import subprocess
import sys
from pathlib import Path

TOOL = Path(__file__).resolve().parents[2] / "tools" / "gpt_cost.py"


def _llm(cache_writes: int) -> str:
    details = {"cached_tokens": 0, "cache_write_tokens": cache_writes}
    usage = {"input_tokens": 2 * cache_writes, "input_tokens_details": details}
    return json.dumps({"kind": "llm", "response": {"raw_response": {"usage": usage}}})


def _run(tmp_path: Path, ledger: Path) -> subprocess.CompletedProcess[str]:
    out = tmp_path / "cost.json"
    args = ["--models", str(tmp_path / "model"), "--ledger", str(ledger), "--out", str(out)]
    return subprocess.run([sys.executable, str(TOOL), *args], capture_output=True, text=True)


def test_the_cache_writes_of_every_traced_call_are_priced_at_their_list_price(
    tmp_path: Path,
) -> None:
    traces = tmp_path / "model" / "off" / "test-p-r0" / "traces"
    traces.mkdir(parents=True)
    lines = [json.dumps({"kind": "start"}), _llm(1_000_000), json.dumps({"kind": "tool"})]
    (traces / "test-001-r0.jsonl").write_text("\n".join([*lines, _llm(200_000)]) + "\n")
    ledger = tmp_path / "ledger.jsonl"
    costs = ["0.5", "0.25", "0.25"]
    ledger.write_text("".join(json.dumps({"cost_usd": c}) + "\n" for c in costs))
    done = _run(tmp_path, ledger)
    assert done.returncode == 0, done.stderr
    found = json.loads((tmp_path / "cost.json").read_text())
    assert found["ledger_usd"] == "1.0000"
    assert found["ledger_calls"] == 3
    assert found["traced_calls"] == 2
    assert found["cache_write_tokens"] == 1_200_000
    assert found["billed_usd"] == "1.0300"


def test_a_missing_ledger_or_an_llm_call_without_its_cache_writes_is_refused(
    tmp_path: Path,
) -> None:
    traces = tmp_path / "model" / "traces"
    traces.mkdir(parents=True)
    (traces / "a.jsonl").write_text(_llm(10) + "\n")
    assert _run(tmp_path, tmp_path / "absent.jsonl").returncode == 2
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text(json.dumps({"cost_usd": "1"}) + "\n")
    bare = {"kind": "llm", "response": {"raw_response": {"usage": {"input_tokens": 5}}}}
    (traces / "b.jsonl").write_text(json.dumps(bare) + "\n")
    done = _run(tmp_path, ledger)
    assert done.returncode == 2
    assert "b.jsonl" in done.stderr
