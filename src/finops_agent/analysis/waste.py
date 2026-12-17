"""Find idle and orphaned resources and turn them into savings recommendations."""

from __future__ import annotations

from finops_agent.models import ActionType, Recommendation, Resource, Severity


def _instance(r: Resource, cpu_threshold: float) -> Recommendation | None:
    cpu = r.attributes.get("avg_cpu")
    if r.attributes.get("state") != "running" or cpu is None or cpu >= cpu_threshold:
        return None
    itype = r.attributes.get("instance_type", "instance")
    if cpu < cpu_threshold / 2:
        return Recommendation(
            resource_id=r.resource_id,
            resource_type=r.resource_type,
            region=r.region,
            action=ActionType.STOP_INSTANCE,
            title=f"Stop idle {itype}",
            rationale=f"Average CPU {cpu}% over the lookback window; likely unused.",
            estimated_monthly_savings=r.monthly_cost,
            risk=Severity.HIGH if r.tags.get("environment") == "prod" else Severity.MEDIUM,
        )
    return Recommendation(
        resource_id=r.resource_id,
        resource_type=r.resource_type,
        region=r.region,
        action=ActionType.RIGHTSIZE_INSTANCE,
        title=f"Rightsize under-used {itype}",
        rationale=f"Average CPU {cpu}%; one size down should halve the cost.",
        estimated_monthly_savings=round(r.monthly_cost / 2, 2),
        risk=Severity.MEDIUM,
    )


def _orphan(r: Resource, snapshot_max_age_days: int) -> Recommendation | None:
    a = r.attributes
    if r.resource_type == "ebs_volume" and a.get("state") == "available":
        action, title = ActionType.DELETE_VOLUME, f"Delete unattached {a.get('size_gb')} GB volume"
        why = "Volume is not attached to any instance. Snapshot first if the data matters."
    elif r.resource_type == "elastic_ip" and a.get("associated") is False:
        action, title = ActionType.RELEASE_ADDRESS, f"Release idle Elastic IP {a.get('public_ip')}"
        why = "AWS charges for public IPv4 addresses that are not in use."
    elif r.resource_type == "ebs_snapshot" and a.get("age_days", 0) > snapshot_max_age_days:
        action, title = ActionType.DELETE_SNAPSHOT, f"Delete {a.get('age_days')}-day-old snapshot"
        why = f"Older than the {snapshot_max_age_days}-day retention target."
    else:
        return None
    return Recommendation(
        resource_id=r.resource_id,
        resource_type=r.resource_type,
        region=r.region,
        action=action,
        title=title,
        rationale=why,
        estimated_monthly_savings=r.monthly_cost,
        risk=Severity.LOW if action is ActionType.RELEASE_ADDRESS else Severity.MEDIUM,
    )


def find_waste(
    resources: list[Resource], cpu_threshold: float = 5.0, snapshot_max_age_days: int = 90
) -> list[Recommendation]:
    recs: list[Recommendation] = []
    for r in resources:
        rec = (
            _instance(r, cpu_threshold)
            if r.resource_type == "ec2_instance"
            else _orphan(r, snapshot_max_age_days)
        )
        if rec:
            recs.append(rec)
    return sorted(recs, key=lambda x: x.estimated_monthly_savings, reverse=True)
