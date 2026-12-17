import asyncio
from datetime import date

from finops_agent.config import Settings
from finops_agent.mcp_server import create_server
from finops_agent.providers.mock import MockProvider
from finops_agent.tools import build_registry

TODAY = date(2026, 12, 17)


def _server():
    return create_server(build_registry(MockProvider(today=TODAY), Settings(), today=TODAY))


def test_server_lists_every_tool_as_read_only():
    tools = asyncio.run(_server().list_tools())
    assert {t.name for t in tools} == {
        "get_cost_summary",
        "detect_cost_anomalies",
        "forecast_spend",
        "find_waste",
        "check_tag_compliance",
        "plan_remediation",
    }
    assert all(t.annotations.read_only_hint for t in tools)


def test_schema_inferred_from_signature():
    tools = {t.name: t for t in asyncio.run(_server().list_tools())}
    assert "days" in tools["get_cost_summary"].input_schema["properties"]
