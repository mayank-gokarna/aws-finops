from datetime import date

from fakes import FakeClient, reply, text, tool_use

from finops_agent.agent import ask
from finops_agent.agent.team import SPECIALISTS, FinOpsTeam
from finops_agent.config import Settings
from finops_agent.providers.mock import MockProvider
from finops_agent.tools import build_registry

TODAY = date(2026, 12, 17)


def _registry():
    return build_registry(MockProvider(today=TODAY), Settings(), today=TODAY)


def test_specialist_tools_exist_in_registry():
    registry = _registry()
    for _, tools in SPECIALISTS.values():
        assert all(name in registry for name in tools)


def test_supervisor_delegates_to_optimizer():
    client = FakeClient(
        reply(tool_use("ask_specialist", {"specialist": "optimizer", "task": "find waste"})),
        reply(tool_use("find_waste", id="toolu_2")),
        reply(text("Three idle resources found.")),
        reply(text("Summary: release the idle IP first.")),
    )
    result = FinOpsTeam(client, _registry(), "model").ask("Where can we save?")
    assert result.text == "Summary: release the idle IP first."
    # The optimizer only sees its own tools.
    assert {t["name"] for t in client.requests[1]["tools"]} == {"find_waste", "plan_remediation"}
    delegated = client.requests[3]["messages"][-1]["content"][0]["content"]
    assert '"tools_used": ["find_waste"]' in delegated


def test_ask_single_agent_mode_uses_all_tools():
    client = FakeClient(reply(text("ok")))
    ask("hi", _registry(), Settings(), client=client, team=False)
    assert len(client.requests[0]["tools"]) == 6
