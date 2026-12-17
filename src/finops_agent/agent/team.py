"""Supervisor + specialist agents. The supervisor delegates through a tool call."""

from __future__ import annotations

from typing import Any

from finops_agent.agent import prompts
from finops_agent.agent.loop import Agent, AgentResult
from finops_agent.tools.registry import Tool, ToolRegistry

SPECIALISTS: dict[str, tuple[str, list[str]]] = {
    "cost_analyst": (
        prompts.COST_ANALYST,
        ["get_cost_summary", "detect_cost_anomalies", "forecast_spend"],
    ),
    "optimizer": (prompts.OPTIMIZER, ["find_waste", "plan_remediation"]),
    "governance": (prompts.GOVERNANCE, ["check_tag_compliance"]),
}


class FinOpsTeam:
    def __init__(
        self,
        client: Any,
        registry: ToolRegistry,
        model: str,
        max_turns: int = 8,
        max_tokens: int = 2048,
    ):
        self.specialists = {
            name: Agent(client, registry.subset(tools), system, model, max_turns, max_tokens)
            for name, (system, tools) in SPECIALISTS.items()
        }
        delegate = Tool(
            "ask_specialist",
            "Delegate a focused task to a specialist agent and get its answer back.",
            self._delegate,
            {
                "type": "object",
                "properties": {
                    "specialist": {"type": "string", "enum": list(SPECIALISTS)},
                    "task": {"type": "string", "description": "What the specialist should do"},
                },
                "required": ["specialist", "task"],
            },
        )
        self.supervisor = Agent(
            client, ToolRegistry([delegate]), prompts.SUPERVISOR, model, max_turns, max_tokens
        )

    def _delegate(self, specialist: str, task: str) -> dict[str, Any]:
        if specialist not in self.specialists:
            raise ValueError(f"unknown specialist: {specialist}")
        result = self.specialists[specialist].run(task)
        return {
            "specialist": specialist,
            "answer": result.text,
            "tools_used": [c.name for c in result.tool_calls],
        }

    def ask(self, question: str) -> AgentResult:
        return self.supervisor.run(question)
