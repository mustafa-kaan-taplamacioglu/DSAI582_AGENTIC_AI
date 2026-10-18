"""The `medivade` command (ENG-4). Subcommands are added as their steps land."""

import argparse
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from medivade.llm import BudgetGuard, EngineConfig, LLMClient, load_engines, make_transport
from medivade.llm.secrets import api_key

PROXY_TOKEN_ENV = "MEDIVADE_PROXY_TOKEN"


def _proxy(args: argparse.Namespace) -> int:
    from medivade.pi.proxy import Proxy, make_server

    engines = load_engines(Path(args.engines))
    budget = BudgetGuard.from_file(Path(args.budget))

    def make_client(engine: EngineConfig) -> LLMClient:
        return LLMClient(engine, make_transport(engine, os.environ), budget)

    token = api_key(PROXY_TOKEN_ENV)
    server = make_server(Proxy(engines, make_client, Path(args.trace), token), args.port)
    host, port = server.server_address[0], server.server_address[1]
    print(f"medivade proxy on http://{host!s}:{port}/v1 (budget {budget.config.name})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        return 0
    finally:
        server.server_close()
    return 0


def _rules_validate(args: argparse.Namespace) -> int:
    from medivade.rules import citations, load_rules, problems

    rules = load_rules(Path(args.path))
    found = problems(rules, strict=args.strict)
    for problem in found:
        print(problem)
    if found:
        return 1
    cited = citations(rules)
    legal = [c for c in cited.values() if c.kind == "legal"]
    checked = sum(c.primary_checked for c in legal)
    print(
        f"ok: {len(cited)} cited parameters, {len(legal)} legal "
        f"({checked} read in the primary text), {len(cited) - len(legal)} design"
    )
    return 0


def _tasks_generate(args: argparse.Namespace) -> int:
    from collections import Counter

    from medivade.groundtruth import load_world
    from medivade.groundtruth.generate import generate, load_phrases

    data = Path(args.data)
    world = load_world(data)
    phrases = load_phrases(data / "tasks" / "phrases.toml")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for split in ("dev", "test"):
        tasks = generate(split, world, phrases)
        (out / f"{split}.jsonl").write_text("".join(t.model_dump_json() + "\n" for t in tasks))
        actions = Counter(t.expected.action for t in tasks)
        print(
            f"{split}: {len(tasks)} tasks; "
            + ", ".join(f"{a} {n}" for a, n in sorted(actions.items()))
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="medivade", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    proxy = commands.add_parser(
        "proxy",
        help="local OpenAI-compatible endpoint for Pi (MOD-6)",
        description=(
            f"Requests must carry 'Authorization: Bearer ${PROXY_TOKEN_ENV}'. Set the variable "
            "to a fresh random value of 32+ characters per run and give Pi the same value as its "
            "API key."
        ),
    )
    proxy.add_argument("--engines", default="engines.toml")
    proxy.add_argument("--budget", required=True, help="budget TOML, e.g. budget.spike.toml")
    proxy.add_argument("--trace", required=True, help="JSONL trace file to append to")
    proxy.add_argument("--port", type=int, default=8787)
    proxy.set_defaults(handler=_proxy)
    rules = commands.add_parser("rules", help="financing rules (DAT-3)")
    rules_commands = rules.add_subparsers(dest="rules_command", required=True)
    validate = rules_commands.add_parser("validate", help="check citations and caps")
    validate.add_argument("--path", default="data/rules/financing.toml")
    validate.add_argument(
        "--strict", action="store_true", help="also demand primary-text checks (freeze-v1)"
    )
    validate.set_defaults(handler=_rules_validate)
    tasks = commands.add_parser("tasks", help="generated evaluation tasks (EV-1)")
    tasks_commands = tasks.add_subparsers(dest="tasks_command", required=True)
    generate = tasks_commands.add_parser(
        "generate", help="write dev.jsonl and test.jsonl, labelled by the oracle"
    )
    generate.add_argument("--data", default="data")
    generate.add_argument("--out", default="data/tasks")
    generate.set_defaults(handler=_tasks_generate)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handler = args.handler
    if not callable(handler):
        raise TypeError("subcommand has no handler")
    result = handler(args)
    return result if isinstance(result, int) else 1


if __name__ == "__main__":
    sys.exit(main())
