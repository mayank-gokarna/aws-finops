from fakes import FakeClient, reply, text, tool_use

from finops_agent.agent.loop import Agent
from finops_agent.tools import Tool, ToolRegistry


def _registry():
    def add(a: int, b: int) -> int:
        return a + b

    def boom() -> None:
        raise RuntimeError("kaput")

    return ToolRegistry([Tool("add", "Add", add), Tool("boom", "Fail", boom)])


def test_returns_text_without_tools():
    client = FakeClient(reply(text("Hello")))
    result = Agent(client, _registry(), "sys", "model").run("hi")
    assert result.text == "Hello"
    assert result.turns == 1
    assert client.requests[0]["tools"][0]["name"] == "add"


def test_runs_tool_and_feeds_result_back():
    client = FakeClient(reply(tool_use("add", {"a": 2, "b": 3})), reply(text("It is 5")))
    result = Agent(client, _registry(), "sys", "model").run("2+3?")
    assert result.text == "It is 5"
    assert [c.name for c in result.tool_calls] == ["add"]
    tool_result = client.requests[1]["messages"][-1]["content"][0]
    assert tool_result == {
        "type": "tool_result",
        "tool_use_id": "toolu_1",
        "content": "5",
        "is_error": False,
    }


def test_tool_errors_are_reported_to_model():
    client = FakeClient(reply(tool_use("boom")), reply(text("Sorry")))
    result = Agent(client, _registry(), "sys", "model").run("go")
    assert result.tool_calls[0].is_error
    assert "kaput" in client.requests[1]["messages"][-1]["content"][0]["content"]


def test_stops_at_turn_limit():
    client = FakeClient(*[reply(tool_use("add", {"a": 1, "b": 1})) for _ in range(2)])
    result = Agent(client, _registry(), "sys", "model", max_turns=2).run("loop")
    assert result.turns == 2
    assert "turn limit" in result.text
