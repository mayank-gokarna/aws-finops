"""`finops` command line: reports, analysis, agent Q&A, MCP server and remediation."""

from __future__ import annotations

import json
import os
from pathlib import Path

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.table import Table

from finops_agent.config import Settings
from finops_agent.guardrails import Guardrails
from finops_agent.providers import get_provider
from finops_agent.tools import build_registry

app = typer.Typer(help="Agentic AWS FinOps toolkit.", no_args_is_help=True)
console = Console()


def _registry():
    settings = Settings()
    return settings, build_registry(get_provider(settings), settings)


def _call(name: str, **args):
    _, registry = _registry()
    return json.loads(registry.call(name, args))


@app.command()
def report(output: Path | None = typer.Option(None, "--output", "-o", help="Write Markdown")):
    """Full FinOps report: spend, forecast, anomalies, savings and tagging."""
    from finops_agent.report import build_report

    _, registry = _registry()
    markdown = build_report(registry)
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(markdown)
        console.print(f"Report written to {output}")
    else:
        console.print(Markdown(markdown))


@app.command()
def anomalies(days: int = typer.Option(60, help="History to scan")):
    """Spend spikes per service, largest cost impact first."""
    table = Table("Day", "Service", "Actual", "Expected", "Impact", "Severity")
    for a in _call("detect_cost_anomalies", days=days):
        table.add_row(
            a["day"],
            a["service"],
            f"${a['amount']:,.2f}",
            f"${a['expected']:,.2f}",
            f"${a['impact']:,.2f}",
            a["severity"],
        )
    console.print(table)


@app.command()
def waste():
    """Idle and orphaned resources with estimated monthly savings."""
    recs = _call("find_waste")
    table = Table("Resource", "Region", "Recommendation", "Saving/month", "Risk")
    for r in recs:
        table.add_row(
            r["resource_id"],
            r["region"],
            r["title"],
            f"${r['estimated_monthly_savings']:,.2f}",
            r["risk"],
        )
    console.print(table)
    total = sum(r["estimated_monthly_savings"] for r in recs)
    console.print(f"[bold]Total potential savings: ${total:,.2f}/month[/bold]")


@app.command()
def forecast(horizon: int = typer.Option(30, help="Days ahead")):
    """Projected spend for the coming period."""
    f = _call("forecast_spend", horizon_days=horizon)
    console.print(
        f"Next {horizon} days: [bold]${f['predicted_total']:,.2f}[/bold] "
        f"(trend {f['slope_per_day']:+.2f}/day, {f['method']})"
    )


@app.command()
def ask(
    question: str,
    single: bool = typer.Option(False, "--single", help="One agent instead of the team"),
):
    """Ask the Claude FinOps agent team a question in plain English."""
    from finops_agent.agent import ask as run_agent

    if not os.environ.get("ANTHROPIC_API_KEY"):
        console.print("[red]Set ANTHROPIC_API_KEY to use the agents.[/red]")
        raise typer.Exit(1)
    settings, registry = _registry()
    with console.status("Agents are working..."):
        result = run_agent(question, registry, settings, team=not single)
    console.print(Markdown(result.text))
    used = ", ".join(c.name for c in result.tool_calls) or "none"
    console.print(f"[dim]{result.turns} turns; tools: {used}[/dim]")


@app.command()
def mcp(transport: str = typer.Option("stdio", help="stdio, sse or streamable-http")):
    """Serve the FinOps tools to MCP clients such as Claude Code or Claude Desktop."""
    from finops_agent.mcp_server import create_server

    _, registry = _registry()
    create_server(registry).run(transport)  # type: ignore[arg-type]


@app.command()
def remediate(apply: bool = typer.Option(False, "--apply", help="Make real changes")):
    """Show the guardrailed remediation plan and execute it (dry-run unless --apply)."""
    from finops_agent.remediation import RemediationPlan, execute_plan

    settings, registry = _registry()
    plan = RemediationPlan.model_validate_json(registry.call("plan_remediation"))
    table = Table("Resource", "Action", "Saving/month", "Allowed", "Reason")
    for a in plan.actions:
        r = a.recommendation
        table.add_row(
            r.resource_id,
            r.action.value,
            f"${r.estimated_monthly_savings:,.2f}",
            "yes" if a.allowed else "[red]no[/red]",
            a.reason,
        )
    console.print(table)
    if settings.provider != "aws":
        console.print("[yellow]Mock provider: nothing to execute.[/yellow]")
        return
    if apply and not typer.confirm(f"Apply {len(plan.approved)} changes to AWS?"):
        raise typer.Abort()

    import boto3

    session = boto3.Session(profile_name=settings.aws_profile)
    guardrails = Guardrails(
        settings.allow_writes, settings.protected_tag, settings.max_actions_per_run
    )
    results = execute_plan(
        plan,
        lambda region: session.client("ec2", region_name=region),
        guardrails,
        dry_run=not apply,
    )
    for res in results:
        console.print(f"{res.resource_id}: {res.status} {res.message}")


if __name__ == "__main__":  # pragma: no cover
    app()
