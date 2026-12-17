"""Daily spend per service from AWS Cost Explorer."""

from __future__ import annotations

from datetime import date
from typing import Any

from finops_agent.models import CostPoint


def fetch_daily_costs(ce: Any, start: date, end: date) -> list[CostPoint]:
    """Return unblended daily cost grouped by service, following pagination."""
    points: list[CostPoint] = []
    token: str | None = None
    while True:
        kwargs: dict[str, Any] = {
            "TimePeriod": {"Start": start.isoformat(), "End": end.isoformat()},
            "Granularity": "DAILY",
            "Metrics": ["UnblendedCost"],
            "GroupBy": [{"Type": "DIMENSION", "Key": "SERVICE"}],
        }
        if token:
            kwargs["NextPageToken"] = token
        response = ce.get_cost_and_usage(**kwargs)
        for result in response["ResultsByTime"]:
            day = date.fromisoformat(result["TimePeriod"]["Start"])
            for group in result.get("Groups", []):
                metric = group["Metrics"]["UnblendedCost"]
                points.append(
                    CostPoint(
                        day=day,
                        service=group["Keys"][0],
                        amount=round(float(metric["Amount"]), 4),
                        currency=metric.get("Unit", "USD"),
                    )
                )
        token = response.get("NextPageToken")
        if not token:
            return points
