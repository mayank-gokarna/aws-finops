"""Spend totals and per-service breakdown."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from finops_agent.models import CostPoint, CostSummary, ServiceCost


def daily_totals(points: list[CostPoint]) -> list[tuple[date, float]]:
    totals: dict[date, float] = defaultdict(float)
    for p in points:
        totals[p.day] += p.amount
    return sorted(totals.items())


def summarize_costs(points: list[CostPoint], top: int = 10) -> CostSummary:
    if not points:
        raise ValueError("no cost data in the requested window")
    by_service: dict[str, float] = defaultdict(float)
    for p in points:
        by_service[p.service] += p.amount
    total = sum(by_service.values())
    days = {p.day for p in points}
    ranked = sorted(by_service.items(), key=lambda kv: kv[1], reverse=True)[:top]
    return CostSummary(
        start=min(days),
        end=max(days) + timedelta(days=1),
        total=round(total, 2),
        daily_average=round(total / len(days), 2),
        by_service=[
            ServiceCost(service=s, amount=round(a, 2), share=round(a / total, 3) if total else 0)
            for s, a in ranked
        ],
    )
