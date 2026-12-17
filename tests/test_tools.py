import json
from datetime import date

import pytest

from finops_agent.config import Settings
from finops_agent.providers.mock import MockProvider
from finops_agent.tools import Tool, ToolRegistry, build_registry

TODAY = date(2026, 12, 17)


@pytest.fixture
def registry():
    return build_registry(MockProvider(today=TODAY), Settings(), today=TODAY)


def test_registry_exposes_all_tools(registry):
    assert set(registry.names) == {
        "get_cost_summary",
        "detect_cost_anomalies",
        "forecast_spend",
        "find_waste",
        "check_tag_compliance",
        "plan_remediation",
    }


def test_specs_match_anthropic_format(registry):
    for spec in registry.specs():
        assert set(spec) == {"name", "description", "input_schema"}
        assert spec["input_schema"]["type"] == "object"


def test_call_returns_json(registry):
    summary = json.loads(registry.call("get_cost_summary", {"days": 7}))
    assert summary["total"] > 0
    assert len(summary["by_service"]) == 5


def test_plan_remediation_filters_by_resource(registry):
    plan = json.loads(registry.call("plan_remediation", {"resource_ids": ["vol-0f00000000000001"]}))
    assert [a["recommendation"]["resource_id"] for a in plan["actions"]] == ["vol-0f00000000000001"]


def test_subset_and_duplicates():
    reg = ToolRegistry([Tool("a", "A", lambda: 1), Tool("b", "B", lambda: 2)])
    assert reg.subset(["b"]).names == ["b"]
    with pytest.raises(ValueError):
        reg.register(Tool("a", "again", lambda: 3))
    with pytest.raises(KeyError):
        reg.call("missing")
