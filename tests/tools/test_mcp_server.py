"""The MCP server lists `finance_apr` and answers it; a bad argument is an error result."""

from decimal import Decimal

import anyio
import pytest
from mcp import Client

from medivade.tools.finance_apr import AprInput, finance_apr
from medivade.tools.mcp_server import build_server


def test_finance_apr_gives_the_is_bankasi_ymo() -> None:
    result = finance_apr(AprInput(net_disbursed_kurus=995_000, instalment_kurus=88_849, months=12))
    assert result.ymo_percent == Decimal("13.75")


@pytest.mark.parametrize("months", [0, 121])
def test_out_of_range_input_is_rejected(months: int) -> None:
    with pytest.raises(ValueError):
        AprInput(net_disbursed_kurus=1, instalment_kurus=1, months=months)


def test_server_lists_and_runs_finance_apr_in_process() -> None:
    async def scenario() -> tuple[list[str], str, bool]:
        async with Client(build_server()) as client:
            listed = await client.list_tools()
            good = await client.call_tool(
                "finance_apr",
                {"net_disbursed_kurus": 995_000, "instalment_kurus": 88_849, "months": 12},
            )
            bad = await client.call_tool(
                "finance_apr",
                {"net_disbursed_kurus": 995_000, "instalment_kurus": 88_849, "months": 0},
            )
            return [t.name for t in listed.tools], str(good.structured_content), bad.is_error

    names, good, bad_is_error = anyio.run(scenario)
    assert names == ["finance_apr"]
    assert "13.75" in good
    assert bad_is_error
