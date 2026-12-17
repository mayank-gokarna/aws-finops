"""Deterministic sample data so the whole project runs without an AWS account."""

from __future__ import annotations

import random
from datetime import date, timedelta

from finops_agent.models import CostPoint, Resource
from finops_agent.providers.sample_inventory import sample_resources

BASELINE_DAILY: dict[str, float] = {
    "Amazon Elastic Compute Cloud - Compute": 120.0,
    "Amazon Relational Database Service": 65.0,
    "Amazon Simple Storage Service": 18.0,
    "AmazonCloudWatch": 9.0,
    "AWS Lambda": 6.0,
}
SPIKE_SERVICE = "Amazon Elastic Compute Cloud - Compute"
EPOCH = date(2026, 1, 1)


class MockProvider:
    def __init__(self, today: date | None = None, seed: int = 42, spike_days_ago: int = 3):
        self.today = today or date.today()
        self.seed = seed
        self.spike_day = self.today - timedelta(days=spike_days_ago)

    def daily_costs(self, start: date, end: date) -> list[CostPoint]:
        points: list[CostPoint] = []
        day = start
        while day < end:
            for service, base in BASELINE_DAILY.items():
                points.append(
                    CostPoint(day=day, service=service, amount=self._amount(day, service, base))
                )
            day += timedelta(days=1)
        return points

    def _amount(self, day: date, service: str, base: float) -> float:
        rng = random.Random(f"{self.seed}-{day.isoformat()}-{service}")
        trend = 1 + 0.001 * (day - EPOCH).days
        amount = base * trend + rng.gauss(0, base * 0.03)
        if day.weekday() >= 5 and service == SPIKE_SERVICE:
            amount *= 0.92
        if day == self.spike_day and service == SPIKE_SERVICE:
            amount *= 2.5
        return round(max(amount, 0.0), 2)

    def resources(self) -> list[Resource]:
        return sample_resources()
