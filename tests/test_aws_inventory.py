from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from finops_agent.providers.aws_inventory import (
    average_cpu,
    discover_addresses,
    discover_snapshots,
    discover_volumes,
)

NOW = datetime(2026, 12, 17, tzinfo=UTC)


class FakeEC2:
    def __init__(self, pages):
        self.pages = pages

    def get_paginator(self, name):
        return SimpleNamespace(paginate=lambda **_: iter(self.pages[name]))

    def describe_addresses(self):
        return self.pages["describe_addresses"]


def test_average_cpu_handles_missing_datapoints():
    cw = SimpleNamespace(get_metric_statistics=lambda **_: {"Datapoints": []})
    assert average_cpu(cw, "i-1", 14, NOW) is None
    cw = SimpleNamespace(
        get_metric_statistics=lambda **_: {"Datapoints": [{"Average": 2}, {"Average": 4}]}
    )
    assert average_cpu(cw, "i-1", 14, NOW) == 3.0


def test_discover_volumes_maps_state_and_tags():
    ec2 = FakeEC2(
        {
            "describe_volumes": [
                {
                    "Volumes": [
                        {
                            "VolumeId": "vol-1",
                            "VolumeType": "gp3",
                            "Size": 10,
                            "State": "available",
                            "Tags": [{"Key": "owner", "Value": "me"}],
                        },
                    ]
                }
            ]
        }
    )
    [vol] = discover_volumes(ec2, "eu-west-2")
    assert vol.attributes["state"] == "available"
    assert vol.tags == {"owner": "me"}
    assert vol.monthly_cost > 0


def test_discover_addresses_marks_unassociated():
    ec2 = FakeEC2(
        {
            "describe_addresses": {
                "Addresses": [
                    {"AllocationId": "eipalloc-1", "PublicIp": "1.1.1.1"},
                    {"AllocationId": "eipalloc-2", "PublicIp": "2.2.2.2", "AssociationId": "a-1"},
                ]
            }
        }
    )
    idle, used = discover_addresses(ec2, "eu-west-2")
    assert idle.attributes["associated"] is False and idle.monthly_cost > 0
    assert used.attributes["associated"] is True and used.monthly_cost == 0


def test_discover_snapshots_computes_age():
    ec2 = FakeEC2(
        {
            "describe_snapshots": [
                {
                    "Snapshots": [
                        {
                            "SnapshotId": "snap-1",
                            "VolumeSize": 20,
                            "StartTime": NOW - timedelta(days=100),
                        },
                    ]
                }
            ]
        }
    )
    [snap] = discover_snapshots(ec2, "eu-west-2", now=NOW)
    assert snap.attributes["age_days"] == 100
