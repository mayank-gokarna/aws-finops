"""Claude-powered agents: a tool-use loop and a supervisor/specialist team."""

from __future__ import annotations

from typing import Any

from finops_agent.agent.loop import Agent, AgentResult
from finops_agent.agent.prompts import SINGLE_AGENT
from finops_agent.agent.team import FinOpsTeam
from finops_agent.config import Settings
from finops_agent.tools.registry import ToolRegistry

__all__ = ["Agent", "AgentResult", "FinOpsTeam", "ask"]


def ask(
    question: str,
    registry: ToolRegistry,
    settings: Settings,
    client: Any = None,
    team: bool = True,
) -> AgentResult:
    """Answer a FinOps question with the specialist team, or one agent if team=False."""
    if client is None:
        from anthropic import Anthropic

        client = Anthropic()
    if team:
        return FinOpsTeam(
            client, registry, settings.model, settings.max_turns, settings.max_tokens
        ).ask(question)
    agent = Agent(
        client, registry, SINGLE_AGENT, settings.model, settings.max_turns, settings.max_tokens
    )
    return agent.run(question)
