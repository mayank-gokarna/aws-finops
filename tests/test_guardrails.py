import pytest

from finops_agent.guardrails import Guardrails
from finops_agent.models import ActionType, Recommendation, Resource, Severity


def _rec(risk=Severity.MEDIUM):
    return Recommendation(
        resource_id="i-1",
        resource_type="ec2_instance",
        region="eu-west-2",
        action=ActionType.STOP_INSTANCE,
        title="Stop",
        rationale="idle",
        estimated_monthly_savings=10,
        risk=risk,
    )


def _resource(**tags):
    return Resource(resource_id="i-1", resource_type="ec2_instance", region="eu-west-2", tags=tags)


def test_protected_tag_blocks():
    decision = Guardrails().evaluate(_rec(), _resource(**{"finops:protected": "true"}))
    assert not decision.allowed
    assert "finops:protected" in decision.reason


def test_high_risk_in_prod_blocks():
    assert not Guardrails().evaluate(_rec(Severity.HIGH), _resource(environment="prod")).allowed


def test_missing_resource_blocks():
    assert not Guardrails().evaluate(_rec(), None).allowed


def test_ordinary_change_allowed():
    assert Guardrails().evaluate(_rec(), _resource(environment="dev")).allowed


def test_writes_disabled_by_default():
    with pytest.raises(PermissionError):
        Guardrails().assert_can_write()
    Guardrails(allow_writes=True).assert_can_write()
