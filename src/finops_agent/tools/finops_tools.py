"""The FinOps tool set. Every tool is read-only; remediation is planned, never applied."""

from __future__ import annotations

from datetime import date, timedelta

from finops_agent.analysis.anomalies import detect_anomalies
from finops_agent.analysis.forecast import forecast_spend as _forecast
from finops_agent.analysis.summary import summarize_costs
from finops_agent.analysis.tagging import check_tags
from finops_agent.analysis.waste import find_waste as _find_waste
from finops_agent.config import Settings
from finops_agent.guardrails import Guardrails
from finops_agent.models import Anomaly, CostSummary, Forecast, Recommendation, TagCompliance
from finops_agent.providers.base import CostProvider
from finops_agent.remediation import RemediationPlan, build_plan
from finops_agent.tools.registry import Tool, ToolRegistry


def _int(description: str, default: int, maximum: int = 365) -> dict:
    return {
        "type": "integer",
        "minimum": 1,
        "maximum": maximum,
        "default": default,
        "description": description,
    }


def build_registry(
    provider: CostProvider, settings: Settings, today: date | None = None
) -> ToolRegistry:
    today = today or date.today()
    guardrails = Guardrails(
        settings.allow_writes, settings.protected_tag, settings.max_actions_per_run
    )

    def costs(days: int):
        return provider.daily_costs(today - timedelta(days=days), today)

    def get_cost_summary(days: int = 30) -> CostSummary:
        return summarize_costs(costs(days))

    def detect_cost_anomalies(days: int = 60) -> list[Anomaly]:
        return detect_anomalies(
            costs(days),
            settings.anomaly_window_days,
            settings.anomaly_threshold,
            settings.anomaly_min_impact,
        )

    def forecast_spend(horizon_days: int = 30, history_days: int = 60) -> Forecast:
        return _forecast(costs(history_days), horizon_days)

    def find_waste() -> list[Recommendation]:
        return _find_waste(
            provider.resources(), settings.idle_cpu_threshold, settings.snapshot_max_age_days
        )

    def check_tag_compliance(required_tags: list[str] | None = None) -> TagCompliance:
        return check_tags(provider.resources(), required_tags or settings.required_tags)

    def plan_remediation(resource_ids: list[str] | None = None) -> RemediationPlan:
        resources = provider.resources()
        recs = _find_waste(resources, settings.idle_cpu_threshold, settings.snapshot_max_age_days)
        if resource_ids:
            recs = [r for r in recs if r.resource_id in set(resource_ids)]
        return build_plan(recs, resources, guardrails)

    return ToolRegistry(
        [
            Tool(
                "get_cost_summary",
                "Total spend, daily average and top services over the last N days.",
                get_cost_summary,
                {"type": "object", "properties": {"days": _int("Look-back window in days", 30)}},
            ),
            Tool(
                "detect_cost_anomalies",
                "Days where a service's spend spiked well above its recent "
                "baseline, largest impact first.",
                detect_cost_anomalies,
                {"type": "object", "properties": {"days": _int("History to scan in days", 60)}},
            ),
            Tool(
                "forecast_spend",
                "Linear forecast of total spend for the next N days.",
                forecast_spend,
                {
                    "type": "object",
                    "properties": {
                        "horizon_days": _int("Days to forecast", 30, 90),
                        "history_days": _int("History to fit on", 60),
                    },
                },
            ),
            Tool(
                "find_waste",
                "Idle instances, unattached volumes, idle Elastic IPs and old "
                "snapshots, with estimated monthly savings.",
                find_waste,
            ),
            Tool(
                "check_tag_compliance",
                "Which resources are missing required cost-allocation tags.",
                check_tag_compliance,
                {
                    "type": "object",
                    "properties": {
                        "required_tags": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Tags to require; defaults to the configured set",
                        }
                    },
                },
            ),
            Tool(
                "plan_remediation",
                "Build a dry-run remediation plan with a guardrail decision per "
                "action. Never changes anything.",
                plan_remediation,
                {
                    "type": "object",
                    "properties": {
                        "resource_ids": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Limit the plan to these resources",
                        }
                    },
                },
            ),
        ]
    )
