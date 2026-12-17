# Architecture

```mermaid
flowchart TB
    user([Engineer / CI]) --> cli[finops CLI]
    ide([Claude Code / Desktop / IDE agent]) --> mcp[MCP server]

    cli -->|ask| sup[Supervisor agent]
    sup -->|ask_specialist| ca[Cost analyst]
    sup -->|ask_specialist| op[Optimizer]
    sup -->|ask_specialist| gov[Governance]

    ca --> tools
    op --> tools
    gov --> tools
    mcp --> tools
    cli -->|report / waste / anomalies| tools

    subgraph tools[Typed tool registry: read-only]
        t1[get_cost_summary]
        t2[detect_cost_anomalies]
        t3[forecast_spend]
        t4[find_waste]
        t5[check_tag_compliance]
        t6[plan_remediation]
    end

    tools --> analysis[Deterministic analysis]
    analysis --> provider{{CostProvider}}
    provider --> mock[(Mock data)]
    provider --> aws[(AWS: Cost Explorer, EC2, CloudWatch)]

    t6 --> guard[Guardrails]
    cli -->|remediate --apply| exec[Executor: DryRun first]
    exec --> guard
```

## Layers

| Layer | Module | Responsibility |
|---|---|---|
| Providers | `providers/` | Fetch daily cost per service and resource inventory. `mock` is deterministic; `aws` uses boto3 with read-only calls. |
| Analysis | `analysis/` | Pure functions: summaries, rolling z-score anomalies, linear/EWMA forecast, waste rules, tag compliance. No LLM. |
| Tools | `tools/` | One registry, two consumers. Tool specs follow the Anthropic Messages API; the same handlers are registered on the MCP server. |
| Agents | `agent/` | A plain tool-use loop plus a supervisor that delegates to three specialists, each limited to its own tools. |
| Guardrails | `guardrails.py`, `remediation.py` | Policy per action, caps per run, dry-run by default, explicit opt-in for writes. |
| Interfaces | `cli.py`, `mcp_server.py`, `report.py` | Human, machine and scheduled entry points. |

## Design decisions

**The LLM never does arithmetic.** Every figure comes from a deterministic tool, so
answers can be checked and the analysis layer is unit-tested without any model calls.

**Specialists see only their tools.** Narrow tool sets keep each agent's context small
and stop, say, the governance agent from wandering into remediation.

**Agents plan; humans apply.** `plan_remediation` is the only remediation tool an agent
can call, and it never touches AWS. Execution happens through `finops remediate`, which
runs EC2 calls with `DryRun=True` unless `--apply` is passed, writes are enabled in config,
and the user confirms. Resources tagged `finops:protected=true` and high-risk production
changes are refused by policy, and again by an IAM deny in Terraform.

**Offline first.** The mock provider makes the CLI, MCP server, tests and CI work without
AWS credentials or an API key.

## Extending

- New data source (Azure, GCP, CUR in Athena): implement `CostProvider`.
- New check: add a pure function in `analysis/`, then a `Tool` in `tools/finops_tools.py`.
  It is immediately available to the agents and over MCP.
- New specialist: add an entry to `SPECIALISTS` in `agent/team.py`.
