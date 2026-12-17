# aws-finops

[![CI](https://github.com/mayank-gokarna/aws-finops/actions/workflows/ci.yml/badge.svg)](https://github.com/mayank-gokarna/aws-finops/actions/workflows/ci.yml)

**Agentic FinOps for AWS.** A team of Claude agents analyses spend, hunts down waste and
checks tagging governance through a shared set of typed, read-only tools. The same tools
are served over **MCP**, so Claude Code, Claude Desktop or any MCP client can use them too.
Remediation is planned by agents and applied only by humans, behind guardrails.

```
$ finops ask "Why did spend jump this week and what can we cut?"

EC2 compute spiked on 2026-12-14 to $394.72 against a $155.56 baseline (+$239.16).
Separately, $481.12/month of waste is available: the largest item is an idle
c5.2xlarge ($294.92), but it is tagged finops:protected, so the plan skips it...
```

## Features

- **Supervisor + specialist agents**: a supervisor delegates to a cost analyst, an
  optimizer and a governance agent, each restricted to its own tools.
- **MCP server**: six read-only tools with `readOnlyHint` annotations, for any MCP client.
- **Anomaly detection**: rolling z-score per service with a minimum dollar impact.
- **Forecasting**: linear trend or EWMA on daily totals.
- **Waste discovery**: idle or under-used EC2, unattached EBS, idle Elastic IPs, stale
  snapshots, each with an estimated monthly saving and a risk level.
- **Tag governance**: compliance rate and missing-tag counts for cost allocation.
- **Guardrailed remediation**: protected-tag and prod-risk policies, per-run caps,
  EC2 `DryRun` by default, explicit opt-in for writes.
- **Offline mode**: deterministic mock data, so everything runs without AWS or an API key.
- **Infra as code**: Terraform for a least-privilege role, budgets and Cost Anomaly
  Detection, plus a scheduled GitHub Actions report using OIDC.

## Quick start

```bash
git clone https://github.com/mayank-gokarna/aws-finops && cd aws-finops
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

finops report            # full Markdown report on mock data
finops waste             # savings opportunities
finops anomalies         # spend spikes
finops forecast          # next 30 days
finops remediate         # guardrailed plan (dry-run)

export ANTHROPIC_API_KEY=...
finops ask "Give me the three biggest savings and who owns them"
finops ask --single "What's our tag compliance?"   # one agent, all tools
```

## Use it from Claude Code or Claude Desktop (MCP)

```bash
claude mcp add aws-finops -- finops mcp
```

or add [`examples/mcp.json`](examples/mcp.json) to your client's MCP config. Then ask
your assistant things like *"use aws-finops to find idle resources in eu-west-2"*.

## Point it at a real AWS account

1. Deploy the read-only role: `cd infra/terraform && cp terraform.tfvars.example terraform.tfvars && terraform apply`
2. Configure a profile that assumes the `agent_role_arn` output.
3. Run with live data:

```bash
export FINOPS_PROVIDER=aws FINOPS_AWS_PROFILE=finops FINOPS_REGIONS='["eu-west-2","us-east-1"]'
finops report -o reports/finops.md
```

Cost Explorer charges $0.01 per API request; a full report makes a handful.

## Configuration

All settings are environment variables with the `FINOPS_` prefix (or a `.env` file);
see [`.env.example`](.env.example). Highlights:

| Variable | Default | Purpose |
|---|---|---|
| `FINOPS_PROVIDER` | `mock` | `mock` or `aws` |
| `FINOPS_MODEL` | `claude-sonnet-5-5` | Claude model for the agents |
| `FINOPS_ANOMALY_THRESHOLD` | `3.0` | z-score that counts as a spike |
| `FINOPS_IDLE_CPU_THRESHOLD` | `5` | average CPU % below which an instance is idle |
| `FINOPS_ALLOW_WRITES` | `false` | must be `true` for `remediate --apply` |
| `FINOPS_PROTECTED_TAG` | `finops:protected` | tag that blocks any remediation |

## Safety model

1. Agents only have read-only tools. `plan_remediation` returns a plan and changes nothing.
2. Every planned action passes policy: protected tags and high-risk production changes
   are refused, and each run is capped.
3. `finops remediate` runs EC2 calls with `DryRun=True`. Real changes need `--apply`,
   `FINOPS_ALLOW_WRITES=true` and an interactive confirmation.
4. The Terraform role is read-only unless `enable_remediation = true`, and even then an
   IAM deny protects tagged resources.

## Project layout

```
src/finops_agent/
  providers/      mock + AWS (Cost Explorer, EC2, CloudWatch)
  analysis/       summary, anomalies, forecast, waste, tagging
  tools/          tool registry shared by agents and MCP
  agent/          tool-use loop, prompts, supervisor/specialist team
  guardrails.py   remediation policy
  remediation.py  plan builder and dry-run executor
  mcp_server.py   MCP server
  report.py       Markdown report
  cli.py          finops CLI
infra/terraform/  IAM role, budgets, anomaly detection
tests/            offline test suite (fake Anthropic client, botocore stubs)
```

More detail in [docs/architecture.md](docs/architecture.md).

## Development

```bash
make install   # editable install with dev tools
make lint      # ruff
make test      # pytest with coverage
make docker    # build and run the container on mock data
```

## Roadmap

- Savings Plans and Reserved Instance coverage and utilisation
- Cost and Usage Report (CUR 2.0) via Athena for line-item detail
- Compute Optimizer recommendations for rightsizing targets
- Slack delivery of the weekly report and anomaly alerts
