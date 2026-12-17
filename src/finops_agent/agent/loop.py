"""A minimal Claude tool-use loop: call the model, run requested tools, repeat."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from finops_agent.tools.registry import ToolRegistry

log = logging.getLogger(__name__)


@dataclass
class ToolCall:
    name: str
    arguments: dict[str, Any]
    is_error: bool = False


@dataclass
class AgentResult:
    text: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    turns: int = 0


def _block_param(block: Any) -> dict[str, Any]:
    if block.type == "text":
        return {"type": "text", "text": block.text}
    if block.type == "tool_use":
        return {"type": "tool_use", "id": block.id, "name": block.name, "input": block.input}
    raise ValueError(f"unsupported content block: {block.type}")


class Agent:
    def __init__(
        self,
        client: Any,
        registry: ToolRegistry,
        system: str,
        model: str,
        max_turns: int = 8,
        max_tokens: int = 2048,
    ):
        self.client = client
        self.registry = registry
        self.system = system
        self.model = model
        self.max_turns = max_turns
        self.max_tokens = max_tokens

    def run(self, prompt: str) -> AgentResult:
        messages: list[dict[str, Any]] = [{"role": "user", "content": prompt}]
        calls: list[ToolCall] = []
        for turn in range(1, self.max_turns + 1):
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=self.system,
                tools=self.registry.specs(),
                messages=messages,
            )
            messages.append(
                {"role": "assistant", "content": [_block_param(b) for b in response.content]}
            )
            if response.stop_reason != "tool_use":
                text = "".join(b.text for b in response.content if b.type == "text")
                return AgentResult(text=text.strip(), tool_calls=calls, turns=turn)
            messages.append({"role": "user", "content": self._run_tools(response.content, calls)})
        return AgentResult(
            text="Stopped: reached the turn limit before finishing.",
            tool_calls=calls,
            turns=self.max_turns,
        )

    def _run_tools(self, content: list[Any], calls: list[ToolCall]) -> list[dict[str, Any]]:
        results = []
        for block in content:
            if block.type != "tool_use":
                continue
            try:
                output, is_error = self.registry.call(block.name, block.input), False
            except Exception as exc:  # surfaced to the model so it can recover
                log.warning("tool %s failed: %s", block.name, exc)
                output, is_error = f"{type(exc).__name__}: {exc}", True
            calls.append(ToolCall(block.name, dict(block.input or {}), is_error))
            results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": output,
                    "is_error": is_error,
                }
            )
        return results
