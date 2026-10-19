"""W1 Pi spike (plan W1 step 5, MOD-4). Not part of any arm; its prompt is thrown away.

For each engine: start the LLM proxy in-process (real LLMClient, budget.spike.toml), write a
throwaway Pi agent directory, run Pi 1.3.0 in RPC mode against the proxy with our MCP server,
send one Turkish question that needs `finance_apr`, and report whether the chain
Pi -> proxy -> engine -> MCP tool -> answer completed.

Pi never sees a provider key: it runs with a scrubbed environment and talks only to the proxy,
which holds the keys. Telemetry, version checks and catalog refreshes are off (PI_TELEMETRY=0,
PI_OFFLINE=1, PI_SKIP_VERSION_CHECK=1), and Pi's state lives in a temporary directory.

Run:  uv run --env-file .env python spikes/pi_spike.py haiku-5-5 glm-5-3-flash ...
"""

import argparse
import json
import os
import secrets
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from medivade.llm import BudgetGuard, EngineConfig, LLMClient, load_engines, make_transport
from medivade.pi.proxy import Proxy, make_server

REPO = Path(__file__).resolve().parents[1]
PI_BIN = REPO / "tools" / "pi" / "node_modules" / ".bin" / "pi"
TRACES = REPO / "runs" / "spikes" / "traces" / "pi"
SYSTEM = (
    "You are a payment plan assistant for health services. Never work out numbers yourself; "
    "call the tool for every calculation. Answer in one English sentence."
)
QUESTION = (
    "A 10,000 TL loan, a 50 TL file fee deducted up front (9,950 TL net), and instalments of "
    "888.49 TL a month for 12 months. What is the annual cost rate?"
)
TIMEOUT_S = 240
PASSED_THROUGH_ENV = ("PATH", "HOME", "LANG", "TMPDIR")


def write_agent_dir(directory: Path, port: int, engines: list[str]) -> None:
    settings = {
        "enableInstallTelemetry": False,
        "enableAnalytics": False,
        "compaction": {"enabled": False},
        "retry": {"enabled": False, "provider": {"maxRetries": 0}},
    }
    models = {
        "providers": {
            "medivade": {
                "baseUrl": f"http://127.0.0.1:{port}/v1",
                "api": "openai-completions",
                "apiKey": "$MEDIVADE_PROXY_TOKEN",
                "models": [{"id": name} for name in engines],
            }
        }
    }
    mcp = {
        "mcpServers": {
            "medivade": {
                "command": sys.executable,
                "args": ["-m", "medivade.tools.mcp_server"],
                "exposure": "direct",
            }
        }
    }
    for name, document in (("settings.json", settings), ("models.json", models), ("mcp.json", mcp)):
        (directory / name).write_text(json.dumps(document, indent=2) + "\n")


def run_pi(engine: str, agent_dir: Path, workdir: Path, token: str) -> dict[str, object]:
    env = {k: os.environ[k] for k in PASSED_THROUGH_ENV if k in os.environ}
    env |= {
        "PI_CODING_AGENT_DIR": str(agent_dir),
        "PI_OFFLINE": "1",
        "PI_TELEMETRY": "0",
        "PI_SKIP_VERSION_CHECK": "1",
        "MEDIVADE_PROXY_TOKEN": token,
    }
    command = [
        str(PI_BIN),
        "--mode", "rpc", "--no-session", "--no-builtin-tools", "--no-context-files",
        "--no-skills", "--no-prompt-templates", "--no-themes", "-ne", "-e", "builtin:mcp",
        "--offline", "--no-approve", "--thinking", "off",
        "--exclude-tools", "list_mcp_resources,list_mcp_resource_templates,read_mcp_resource",
        "--provider", "medivade", "--model", engine, "--system-prompt", SYSTEM,
    ]  # fmt: skip
    process = subprocess.Popen(
        command, cwd=workdir, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )  # fmt: skip
    assert process.stdin is not None and process.stdout is not None
    process.stdin.write(
        json.dumps({"id": "q1", "type": "prompt", "message": QUESTION}).encode() + b"\n"
    )
    process.stdin.flush()
    tools: list[str] = []
    tool_errors: list[str] = []
    final_text = ""
    errors: list[str] = []
    settled = False
    deadline = time.monotonic() + TIMEOUT_S
    while time.monotonic() < deadline and (line := process.stdout.readline()):
        record = json.loads(line)
        kind = record.get("type")
        if kind == "response" and not record.get("success", True):
            errors.append(str(record.get("error")))
            break
        if kind == "tool_execution_start":
            tools.append(str(record.get("toolName")))
        elif kind == "tool_execution_end" and record.get("isError"):
            tool_errors.append(json.dumps(record.get("result"), ensure_ascii=False)[:300])
        elif kind == "message_end":
            message = record.get("message", {})
            if message.get("role") == "assistant":
                if message.get("errorMessage"):
                    errors.append(str(message["errorMessage"])[:300])
                text = "".join(
                    part.get("text", "")
                    for part in message.get("content", [])
                    if part.get("type") == "text"
                )
                final_text = text or final_text
        elif kind == "agent_settled":
            settled = True
            break
    process.stdin.close()
    try:
        process.wait(timeout=20)
    except subprocess.TimeoutExpired:
        process.kill()
    stderr = process.stderr.read().decode(errors="replace") if process.stderr else ""
    return {
        "engine": engine,
        "settled": settled,
        "tools_called": tools,
        "tool_errors": tool_errors,
        "answer": final_text,
        "errors": errors,
        "stderr_tail": stderr[-400:],
        "result": "ok" if settled and tools and final_text and not errors else "check",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engines", nargs="+")
    args = parser.parse_args()
    engines = load_engines(REPO / "engines.toml")
    budget = BudgetGuard.from_file(REPO / "budget.spike.toml")
    token = secrets.token_urlsafe(32)
    TRACES.mkdir(parents=True, exist_ok=True)

    def make_client(engine: EngineConfig) -> LLMClient:
        return LLMClient(engine, make_transport(engine), budget)

    proxy = Proxy(engines, make_client, TRACES / "proxy-trace.jsonl", token)
    server = make_server(proxy, 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    failed = False
    try:
        with tempfile.TemporaryDirectory() as agent, tempfile.TemporaryDirectory() as workdir:
            write_agent_dir(Path(agent), server.server_port, args.engines)
            for name in args.engines:
                summary = run_pi(name, Path(agent), Path(workdir), token)
                failed |= summary["result"] != "ok"
                print(json.dumps(summary, ensure_ascii=False), flush=True)
    finally:
        server.shutdown()
        server.server_close()
    print(json.dumps({"spent_usd": str(budget.spent_usd())}))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
