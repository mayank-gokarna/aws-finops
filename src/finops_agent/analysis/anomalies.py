"""Spend spike detection with a rolling z-score per service."""

from __future__ import annotations

import statistics
from collections import defaultdict
from datetime import date

from finops_agent.models import Anomaly, CostPoint, Severity


def detect_anomalies(
    points: list[CostPoint],
    window: int = 14,
    threshold: float = 3.0,
    min_impact: float = 0.0,
) -> list[Anomaly]:
    """Flag days whose cost sits `threshold` standard deviations above the trailing window.

    Only upward deviations are reported, since overspend is what FinOps teams act on.
    Spikes worth less than `min_impact` dollars are dropped as noise.
    Results are sorted by cost impact, largest first.
    """
    series: dict[str, list[tuple[date, float]]] = defaultdict(list)
    for p in points:
        series[p.service].append((p.day, p.amount))

    anomalies: list[Anomaly] = []
    for service, rows in series.items():
        rows.sort()
        for i in range(window, len(rows)):
            history = [amount for _, amount in rows[i - window : i]]
            mean = statistics.fmean(history)
            # Floor the deviation so perfectly flat series don't divide by ~zero.
            std = max(statistics.pstdev(history), abs(mean) * 0.01, 1e-6)
            day, amount = rows[i]
            z = (amount - mean) / std
            if z >= threshold and amount - mean >= min_impact:
                anomalies.append(
                    Anomaly(
                        day=day,
                        service=service,
                        amount=round(amount, 2),
                        expected=round(mean, 2),
                        z_score=round(z, 2),
                        severity=Severity.HIGH if z >= 2 * threshold else Severity.MEDIUM,
                    )
                )
    return sorted(anomalies, key=lambda a: a.impact, reverse=True)
