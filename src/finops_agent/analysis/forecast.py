"""Short-horizon spend forecasting on daily totals."""

from __future__ import annotations

from typing import Literal

from finops_agent.analysis.summary import daily_totals
from finops_agent.models import CostPoint, Forecast


def _linear_fit(values: list[float]) -> tuple[float, float]:
    n = len(values)
    if n == 1:
        return 0.0, values[0]
    mean_x = (n - 1) / 2
    mean_y = sum(values) / n
    cov = sum((x - mean_x) * (y - mean_y) for x, y in enumerate(values))
    var = sum((x - mean_x) ** 2 for x in range(n))
    slope = cov / var
    return slope, mean_y - slope * mean_x


def _ewma(values: list[float], alpha: float = 0.3) -> float:
    level = values[0]
    for v in values[1:]:
        level = alpha * v + (1 - alpha) * level
    return level


def forecast_spend(
    points: list[CostPoint],
    horizon_days: int = 30,
    method: Literal["linear", "ewma"] = "linear",
) -> Forecast:
    values = [total for _, total in daily_totals(points)]
    if not values:
        raise ValueError("no cost data to forecast from")

    slope = 0.0
    if method == "linear":
        slope, intercept = _linear_fit(values)
        n = len(values)
        daily = [max(0.0, intercept + slope * (n + i)) for i in range(horizon_days)]
    elif method == "ewma":
        daily = [_ewma(values)] * horizon_days
    else:
        raise ValueError(f"unknown forecast method: {method}")

    return Forecast(
        method=method,
        horizon_days=horizon_days,
        daily=[round(v, 2) for v in daily],
        predicted_total=round(sum(daily), 2),
        slope_per_day=round(slope, 4),
    )
