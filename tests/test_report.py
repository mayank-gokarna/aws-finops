from datetime import date

from finops_agent.config import Settings
from finops_agent.providers.mock import MockProvider
from finops_agent.report import build_report
from finops_agent.tools import build_registry

TODAY = date(2026, 12, 17)


def test_report_has_every_section():
    registry = build_registry(MockProvider(today=TODAY), Settings(), today=TODAY)
    report = build_report(registry, today=TODAY)
    assert report.startswith("# AWS FinOps report: 2026-12-17")
    for heading in [
        "## Headline",
        "## Top services",
        "## Anomalies",
        "## Savings opportunities",
        "## Tag compliance",
    ]:
        assert heading in report
    assert "vol-0f00000000000001" in report
    assert "2026-12-14" in report  # the injected spike
