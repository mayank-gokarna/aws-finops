from datetime import date, timedelta

from finops_agent.analysis.anomalies import detect_anomalies
from finops_agent.models import CostPoint, Severity
from finops_agent.providers.mock import SPIKE_SERVICE, MockProvider

TODAY = date(2026, 12, 17)


def _flat(values):
    start = date(2026, 11, 1)
    return [
        CostPoint(day=start + timedelta(days=i), service="svc", amount=v)
        for i, v in enumerate(values)
    ]


def test_flat_series_has_no_anomalies():
    assert detect_anomalies(_flat([10.0] * 30)) == []


def test_spike_on_flat_series_is_high_severity():
    [anomaly] = detect_anomalies(_flat([10.0] * 20 + [25.0]))
    assert anomaly.severity is Severity.HIGH
    assert anomaly.expected == 10
    assert anomaly.impact == 15


def test_small_spikes_below_min_impact_are_noise():
    assert detect_anomalies(_flat([10.0] * 20 + [25.0]), min_impact=20) == []


def test_drops_are_ignored():
    assert detect_anomalies(_flat([10.0] * 20 + [1.0])) == []


def test_finds_injected_spike_in_mock_data():
    provider = MockProvider(today=TODAY, spike_days_ago=3)
    points = provider.daily_costs(TODAY - timedelta(days=60), TODAY)
    top = detect_anomalies(points)[0]
    assert top.service == SPIKE_SERVICE
    assert top.day == TODAY - timedelta(days=3)
