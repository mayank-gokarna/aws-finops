"""Read-only discovery of cost-relevant EC2 resources in one region."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

from finops_agent import pricing
from finops_agent.models import Resource


def _tags(raw: list[dict[str, str]] | None) -> dict[str, str]:
    return {t["Key"]: t["Value"] for t in raw or []}


def average_cpu(cloudwatch: Any, instance_id: str, days: int, now: datetime) -> float | None:
    response = cloudwatch.get_metric_statistics(
        Namespace="AWS/EC2",
        MetricName="CPUUtilization",
        Dimensions=[{"Name": "InstanceId", "Value": instance_id}],
        StartTime=now - timedelta(days=days),
        EndTime=now,
        Period=86400,
        Statistics=["Average"],
    )
    values = [p["Average"] for p in response.get("Datapoints", [])]
    return round(sum(values) / len(values), 2) if values else None


def discover_instances(
    ec2: Any, cloudwatch: Any, region: str, lookback_days: int = 14, now: datetime | None = None
) -> Iterator[Resource]:
    now = now or datetime.now(UTC)
    running = [{"Name": "instance-state-name", "Values": ["running"]}]
    for page in ec2.get_paginator("describe_instances").paginate(Filters=running):
        for reservation in page["Reservations"]:
            for inst in reservation["Instances"]:
                itype = inst["InstanceType"]
                yield Resource(
                    resource_id=inst["InstanceId"],
                    resource_type="ec2_instance",
                    region=region,
                    monthly_cost=pricing.instance_monthly(itype),
                    tags=_tags(inst.get("Tags")),
                    attributes={
                        "state": "running",
                        "instance_type": itype,
                        "avg_cpu": average_cpu(cloudwatch, inst["InstanceId"], lookback_days, now),
                    },
                )


def discover_volumes(ec2: Any, region: str) -> Iterator[Resource]:
    for page in ec2.get_paginator("describe_volumes").paginate():
        for vol in page["Volumes"]:
            yield Resource(
                resource_id=vol["VolumeId"],
                resource_type="ebs_volume",
                region=region,
                monthly_cost=pricing.volume_monthly(vol["VolumeType"], vol["Size"]),
                tags=_tags(vol.get("Tags")),
                attributes={
                    "state": vol["State"],
                    "volume_type": vol["VolumeType"],
                    "size_gb": vol["Size"],
                },
            )


def discover_addresses(ec2: Any, region: str) -> Iterator[Resource]:
    for addr in ec2.describe_addresses()["Addresses"]:
        associated = "AssociationId" in addr
        yield Resource(
            resource_id=addr.get("AllocationId", addr.get("PublicIp", "unknown")),
            resource_type="elastic_ip",
            region=region,
            monthly_cost=0.0 if associated else pricing.idle_eip_monthly(),
            tags=_tags(addr.get("Tags")),
            attributes={"associated": associated, "public_ip": addr.get("PublicIp")},
        )


def discover_snapshots(ec2: Any, region: str, now: datetime | None = None) -> Iterator[Resource]:
    now = now or datetime.now(UTC)
    for page in ec2.get_paginator("describe_snapshots").paginate(OwnerIds=["self"]):
        for snap in page["Snapshots"]:
            yield Resource(
                resource_id=snap["SnapshotId"],
                resource_type="ebs_snapshot",
                region=region,
                monthly_cost=pricing.snapshot_monthly(snap["VolumeSize"]),
                tags=_tags(snap.get("Tags")),
                attributes={
                    "size_gb": snap["VolumeSize"],
                    "age_days": (now - snap["StartTime"]).days,
                },
            )
