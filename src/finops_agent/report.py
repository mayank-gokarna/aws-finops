"""A deterministic Markdown FinOps report built straight from the tools (no LLM needed)."""

from __future__ import annotations

import json
from datetime import date

from finops_agent.tools.registry import ToolRegistry


def _money(value: float) -> str:
    return f"${value:,.2f}"


def _get(registry: ToolRegistry, name: str, **args):
    return json.loads(registry.call(name, args))


def build_report(registry: ToolRegistry, today: date | None = None, days: int = 30) -> str:
    today = today or date.today()
    summary = _get(registry, "get_cost_summary", days=days)
    forecast = _get(registry, "forecast_spend", horizon_days=30)
    anomalies = _get(registry, "detect_cost_anomalies", days=60)
    waste = _get(registry, "find_waste")
    tags = _get(registry, "check_tag_compliance")
    savings = sum(r["estimated_monthly_savings"] for r in waste)

    lines = [
        f"# AWS FinOps report: {today.isoformat()}",
        "",
        "## Headline",
        f"- Spend, last {days} days: **{_money(summary['total'])}** "
        f"({_money(summary['daily_average'])}/day)",
        f"- Forecast, next 30 days: **{_money(forecast['predicted_total'])}** "
        f"(trend {forecast['slope_per_day']:+.2f}/day)",
        f"- Savings identified: **{_money(savings)}/month** across {len(waste)} resources",
        f"- Anomalies in the last 60 days: **{len(anomalies)}**",
        f"- Tag compliance: **{tags['compliance_rate']:.0%}**",
        "",
        "## Top services",
        "| Service | Spend | Share |",
        "|---|---:|---:|",
        *[
            f"| {s['service']} | {_money(s['amount'])} | {s['share']:.0%} |"
            for s in summary["by_service"]
        ],
        "",
        "## Anomalies",
    ]
    if anomalies:
        lines += [
            "| Day | Service | Actual | Expected | Impact | Severity |",
            "|---|---|---:|---:|---:|---|",
        ]
        lines += [
            f"| {a['day']} | {a['service']} | {_money(a['amount'])} | "
            f"{_money(a['expected'])} | {_money(a['impact'])} | {a['severity']} |"
            for a in anomalies[:10]
        ]
    else:
        lines.append("No spend anomalies detected.")
    lines += ["", "## Savings opportunities"]
    if waste:
        lines += ["| Resource | Action | Monthly saving | Risk |", "|---|---|---:|---|"]
        lines += [
            f"| `{r['resource_id']}` | {r['title']} | "
            f"{_money(r['estimated_monthly_savings'])} | {r['risk']} |"
            for r in waste
        ]
    else:
        lines.append("No idle or orphaned resources found.")
    lines += [
        "",
        "## Tag compliance",
        f"{tags['compliant']} of {tags['total']} resources carry all of: "
        f"{', '.join(tags['required_tags'])}.",
        "",
        *[
            f"- `{tag}` missing on {count} resources"
            for tag, count in tags["missing_by_tag"].items()
            if count
        ],
        "",
    ]
    return "\n".join(lines)
