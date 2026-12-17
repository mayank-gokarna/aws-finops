"""Sample resource inventory used by the mock provider."""

from __future__ import annotations

from finops_agent import pricing
from finops_agent.models import Resource


def sample_resources() -> list[Resource]:
    return [*_instances(), *_storage(), *_addresses()]


def _instances() -> list[Resource]:
    specs = [
        ("i-0a1b2c3d4e5f60001", "m5.large", 1.2, {"owner": "web-team", "environment": "dev"}),
        ("i-0a1b2c3d4e5f60002", "m5.xlarge", 3.8, _full_tags("payments", "prod")),
        ("i-0a1b2c3d4e5f60003", "t3.medium", 46.0, _full_tags("platform", "prod")),
        ("i-0a1b2c3d4e5f60004", "c5.2xlarge", 0.7, {"owner": "ml", "finops:protected": "true"}),
    ]
    return [
        Resource(
            resource_id=rid,
            resource_type="ec2_instance",
            region="eu-west-2",
            monthly_cost=pricing.instance_monthly(itype),
            tags=tags,
            attributes={"state": "running", "instance_type": itype, "avg_cpu": cpu},
        )
        for rid, itype, cpu, tags in specs
    ]


def _storage() -> list[Resource]:
    volumes = [
        ("vol-0f00000000000001", "gp2", 100, "available", {"owner": "web-team"}),
        ("vol-0f00000000000002", "gp3", 500, "in-use", _full_tags("payments", "prod")),
        ("vol-0f00000000000003", "gp3", 50, "available", {}),
    ]
    snapshots = [("snap-0e00000000000001", 80, 210), ("snap-0e00000000000002", 120, 12)]
    resources = [
        Resource(
            resource_id=vid,
            resource_type="ebs_volume",
            region="eu-west-2",
            monthly_cost=pricing.volume_monthly(vtype, size),
            tags=tags,
            attributes={"state": state, "volume_type": vtype, "size_gb": size},
        )
        for vid, vtype, size, state, tags in volumes
    ]
    resources += [
        Resource(
            resource_id=sid,
            resource_type="ebs_snapshot",
            region="eu-west-2",
            monthly_cost=pricing.snapshot_monthly(size),
            attributes={"size_gb": size, "age_days": age},
        )
        for sid, size, age in snapshots
    ]
    return resources


def _addresses() -> list[Resource]:
    return [
        Resource(
            resource_id="eipalloc-0d000000000001",
            resource_type="elastic_ip",
            region="eu-west-2",
            monthly_cost=pricing.idle_eip_monthly(),
            attributes={"associated": False, "public_ip": "203.0.113.10"},
        ),
        Resource(
            resource_id="eipalloc-0d000000000002",
            resource_type="elastic_ip",
            region="eu-west-2",
            tags=_full_tags("platform", "prod"),
            attributes={"associated": True, "public_ip": "203.0.113.11"},
        ),
    ]


def _full_tags(owner: str, environment: str) -> dict[str, str]:
    return {"owner": owner, "cost-center": f"cc-{owner}", "environment": environment}
