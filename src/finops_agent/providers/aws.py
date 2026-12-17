"""Live AWS provider built on boto3. Needs read-only permissions only."""

from __future__ import annotations

from datetime import date

import boto3

from finops_agent.models import CostPoint, Resource
from finops_agent.providers.aws_costs import fetch_daily_costs
from finops_agent.providers.aws_inventory import (
    discover_addresses,
    discover_instances,
    discover_snapshots,
    discover_volumes,
)


class AwsProvider:
    def __init__(
        self,
        regions: list[str],
        profile: str | None = None,
        session: boto3.Session | None = None,
        lookback_days: int = 14,
    ):
        self.regions = regions
        self.session = session or boto3.Session(profile_name=profile)
        self.lookback_days = lookback_days

    def daily_costs(self, start: date, end: date) -> list[CostPoint]:
        # Cost Explorer is a global service served from us-east-1.
        ce = self.session.client("ce", region_name="us-east-1")
        return fetch_daily_costs(ce, start, end)

    def resources(self) -> list[Resource]:
        found: list[Resource] = []
        for region in self.regions:
            ec2 = self.session.client("ec2", region_name=region)
            cloudwatch = self.session.client("cloudwatch", region_name=region)
            found += discover_instances(ec2, cloudwatch, region, self.lookback_days)
            found += discover_volumes(ec2, region)
            found += discover_addresses(ec2, region)
            found += discover_snapshots(ec2, region)
        return found
