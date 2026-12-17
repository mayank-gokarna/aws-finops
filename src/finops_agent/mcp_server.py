"""Expose the FinOps tools over the Model Context Protocol.

Any MCP client (Claude Code, Claude Desktop, IDE agents) can then call the same
read-only tools the built-in agents use.
"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from finops_agent.tools.registry import ToolRegistry

INSTRUCTIONS = (
    "Read-only AWS FinOps tools: spend summaries, anomaly detection, forecasting, waste "
    "discovery, tag compliance and dry-run remediation plans. Nothing here changes AWS."
)


def create_server(registry: ToolRegistry, name: str = "aws-finops") -> MCPServer:
    server = MCPServer(name=name, instructions=INSTRUCTIONS)
    read_only = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=True)
    for tool in registry:
        server.add_tool(
            tool.handler, name=tool.name, description=tool.description, annotations=read_only
        )
    return server


def main() -> None:  # pragma: no cover - thin entry point
    from finops_agent.config import get_settings
    from finops_agent.providers import get_provider
    from finops_agent.tools import build_registry

    settings = get_settings()
    create_server(build_registry(get_provider(settings), settings)).run("stdio")


if __name__ == "__main__":  # pragma: no cover
    main()
