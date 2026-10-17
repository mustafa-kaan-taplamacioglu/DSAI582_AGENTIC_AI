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
