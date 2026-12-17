from datetime import date, timedelta

from finops_agent.providers.base import CostProvider
from finops_agent.providers.mock import BASELINE_DAILY, SPIKE_SERVICE, MockProvider

TODAY = date(2026, 12, 17)


def test_implements_protocol():
    assert isinstance(MockProvider(today=TODAY), CostProvider)


def test_daily_costs_cover_every_day_and_service():
    provider = MockProvider(today=TODAY)
    points = provider.daily_costs(TODAY - timedelta(days=10), TODAY)
    assert len(points) == 10 * len(BASELINE_DAILY)
    assert all(p.amount >= 0 for p in points)


def test_data_is_deterministic():
    start = TODAY - timedelta(days=5)
    first = MockProvider(today=TODAY).daily_costs(start, TODAY)
    second = MockProvider(today=TODAY).daily_costs(start, TODAY)
    assert first == second


def test_spike_is_injected():
    provider = MockProvider(today=TODAY, spike_days_ago=3)
    points = provider.daily_costs(TODAY - timedelta(days=7), TODAY)
    ec2 = {p.day: p.amount for p in points if p.service == SPIKE_SERVICE}
    spike = ec2.pop(TODAY - timedelta(days=3))
    assert spike > 2 * max(ec2.values())


def test_resources_include_each_type():
    types = {r.resource_type for r in MockProvider(today=TODAY).resources()}
    assert types == {"ec2_instance", "ebs_volume", "ebs_snapshot", "elastic_ip"}
