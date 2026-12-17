from finops_agent.analysis.tagging import check_tags
from finops_agent.analysis.waste import find_waste
from finops_agent.models import ActionType, Resource, Severity
from finops_agent.providers.sample_inventory import sample_resources


def _instance(cpu, env="dev"):
    return Resource(
        resource_id=f"i-{cpu}",
        resource_type="ec2_instance",
        region="eu-west-2",
        monthly_cost=100,
        tags={"environment": env},
        attributes={"state": "running", "instance_type": "m5.large", "avg_cpu": cpu},
    )


def test_idle_instance_is_stopped_busy_instance_ignored():
    recs = find_waste([_instance(1.0), _instance(60.0)])
    assert [r.action for r in recs] == [ActionType.STOP_INSTANCE]


def test_low_cpu_instance_is_rightsized_for_half_savings():
    [rec] = find_waste([_instance(4.0)])
    assert rec.action is ActionType.RIGHTSIZE_INSTANCE
    assert rec.estimated_monthly_savings == 50


def test_prod_stop_is_high_risk():
    [rec] = find_waste([_instance(1.0, env="prod")])
    assert rec.risk is Severity.HIGH


def test_sample_inventory_findings():
    actions = {r.resource_id: r.action for r in find_waste(sample_resources())}
    assert actions["vol-0f00000000000001"] is ActionType.DELETE_VOLUME
    assert actions["eipalloc-0d000000000001"] is ActionType.RELEASE_ADDRESS
    assert actions["snap-0e00000000000001"] is ActionType.DELETE_SNAPSHOT
    assert "vol-0f00000000000002" not in actions
    assert "snap-0e00000000000002" not in actions
    assert "i-0a1b2c3d4e5f60003" not in actions


def test_waste_sorted_by_savings():
    savings = [r.estimated_monthly_savings for r in find_waste(sample_resources())]
    assert savings == sorted(savings, reverse=True)


def test_tag_compliance_counts_missing_tags():
    result = check_tags(sample_resources(), ["owner", "environment"])
    assert result.total == len(sample_resources())
    assert result.compliant + len(result.non_compliant) == result.total
    assert result.missing_by_tag["owner"] > 0
    assert 0 < result.compliance_rate < 1
