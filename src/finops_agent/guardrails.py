"""Policy checks that every remediation passes through before it can run.

The agents can only *plan* changes. Executing a plan is a separate, human-triggered
step, and even then these rules decide which actions are permitted.
"""

from __future__ import annotations

from dataclasses import dataclass

from finops_agent.models import Recommendation, Resource, Severity

TRUTHY = {"true", "1", "yes"}


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


class Guardrails:
    def __init__(
        self,
        allow_writes: bool = False,
        protected_tag: str = "finops:protected",
        max_actions: int = 10,
    ):
        self.allow_writes = allow_writes
        self.protected_tag = protected_tag
        self.max_actions = max_actions

    def evaluate(self, rec: Recommendation, resource: Resource | None) -> Decision:
        tags = resource.tags if resource else {}
        if tags.get(self.protected_tag, "").lower() in TRUTHY:
            return Decision(False, f"resource carries the {self.protected_tag} tag")
        if rec.risk is Severity.HIGH and tags.get("environment") == "prod":
            return Decision(False, "high-risk change in production needs manual review")
        if resource is None:
            return Decision(False, "resource not found in current inventory")
        return Decision(True, "permitted by policy")

    def assert_can_write(self) -> None:
        if not self.allow_writes:
            raise PermissionError(
                "writes are disabled; set FINOPS_ALLOW_WRITES=true to apply changes"
            )
