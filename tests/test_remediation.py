import pytest
from botocore.exceptions import ClientError

from finops_agent.analysis.waste import find_waste
from finops_agent.guardrails import Guardrails
from finops_agent.models import ActionType
from finops_agent.providers.sample_inventory import sample_resources
from finops_agent.remediation import build_plan, execute_plan


class RecordingEC2:
    """Behaves like EC2 with DryRun: raises DryRunOperation instead of acting."""

    def __init__(self):
        self.calls = []

    def __getattr__(self, method):
        def call(**kwargs):
            self.calls.append((method, kwargs))
            if kwargs.get("DryRun"):
                raise ClientError({"Error": {"Code": "DryRunOperation", "Message": "ok"}}, method)
            return {}

        return call


def _plan(max_actions=10):
    resources = sample_resources()
    return build_plan(find_waste(resources), resources, Guardrails(max_actions=max_actions))


def test_protected_instance_is_not_approved():
    blocked = {a.recommendation.resource_id: a.reason for a in _plan().actions if not a.allowed}
    assert "i-0a1b2c3d4e5f60004" in blocked


def test_max_actions_caps_plan():
    assert len(_plan(max_actions=2).approved) == 2


def test_dry_run_calls_ec2_with_dry_run_flag():
    ec2 = RecordingEC2()
    results = execute_plan(_plan(), lambda region: ec2, Guardrails())
    assert ec2.calls and all(kwargs["DryRun"] for _, kwargs in ec2.calls)
    auto = [r for r in results if r.action is not ActionType.RIGHTSIZE_INSTANCE]
    assert {r.status for r in auto} == {"dry-run-ok"}


def test_rightsizing_is_left_to_a_human():
    results = execute_plan(_plan(), lambda region: RecordingEC2(), Guardrails())
    manual = [r for r in results if r.action is ActionType.RIGHTSIZE_INSTANCE]
    assert manual and all(r.status == "manual" for r in manual)


def test_apply_requires_writes_enabled():
    with pytest.raises(PermissionError):
        execute_plan(_plan(), lambda region: RecordingEC2(), Guardrails(), dry_run=False)
