"""MCP server that exposes Medivade tools to the Pi harness over stdio (MOD-4).

W1 exposes `finance_apr` only, for the Pi spike; W5 registers the single agent's full tool set
from the tool registry.

Run:  uv run python -m medivade.tools.mcp_server
"""

from mcp.server.mcpserver import MCPServer

from medivade.tools.finance_apr import DESCRIPTION, WIRE_NAME, AprInput, AprOutput, finance_apr


def build_server() -> MCPServer[None]:
    """No lifespan state, hence the `None` lifespan type."""
    server: MCPServer[None] = MCPServer(name="medivade-tools")

    @server.tool(name=WIRE_NAME, description=DESCRIPTION)
    def apr(net_disbursed_kurus: int, instalment_kurus: int, months: int) -> AprOutput:
        return finance_apr(
            AprInput(
                net_disbursed_kurus=net_disbursed_kurus,
                instalment_kurus=instalment_kurus,
                months=months,
            )
        )

    return server


if __name__ == "__main__":
    build_server().run("stdio")
