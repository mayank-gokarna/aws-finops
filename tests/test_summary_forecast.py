from datetime import date, timedelta

import pytest

from finops_agent.analysis.forecast import forecast_spend
from finops_agent.analysis.summary import daily_totals, summarize_costs
from finops_agent.models import CostPoint

START = date(2026, 11, 1)


def _series(values, service="svc"):
    return [
        CostPoint(day=START + timedelta(days=i), service=service, amount=v)
        for i, v in enumerate(values)
    ]


def test_summary_ranks_services_and_shares():
    points = _series([10, 10], "a") + _series([30, 30], "b")
    summary = summarize_costs(points)
    assert summary.total == 80
    assert summary.daily_average == 40
    assert [s.service for s in summary.by_service] == ["b", "a"]
    assert summary.by_service[0].share == 0.75
    assert summary.end == START + timedelta(days=2)


def test_summary_rejects_empty():
    with pytest.raises(ValueError):
        summarize_costs([])


def test_daily_totals_sums_services():
    points = _series([1, 2], "a") + _series([3, 4], "b")
    assert [t for _, t in daily_totals(points)] == [4, 6]


def test_linear_forecast_extends_trend():
    forecast = forecast_spend(_series([10, 11, 12, 13]), horizon_days=2)
    assert forecast.daily == [14, 15]
    assert forecast.slope_per_day == 1
    assert forecast.predicted_total == 29


def test_ewma_forecast_is_flat():
    forecast = forecast_spend(_series([10, 10, 10]), horizon_days=3, method="ewma")
    assert forecast.daily == [10, 10, 10]


def test_forecast_never_negative():
    forecast = forecast_spend(_series([30, 20, 10]), horizon_days=5)
    assert min(forecast.daily) == 0
