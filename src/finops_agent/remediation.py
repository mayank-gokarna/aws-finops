"""Turn recommendations into a guardrailed plan, and execute it (dry-run by default)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from botocore.exceptions import ClientError
from pydantic import BaseModel, computed_field

from finops_agent.guardrails import Guardrails
from finops_agent.models import ActionType, Recommendation, Resource

# Each automatable action maps to an EC2 API call that supports DryRun.
EC2_CALLS: dict[ActionType, tuple[str, Callable[[str], dict[str, Any]]]] = {
    ActionType.STOP_INSTANCE: ("stop_instances", lambda rid: {"InstanceIds": [rid]}),
    ActionType.DELETE_VOLUME: ("delete_volume", lambda rid: {"VolumeId": rid}),
    ActionType.RELEASE_ADDRESS: ("release_address", lambda rid: {"AllocationId": rid}),
    ActionType.DELETE_SNAPSHOT: ("delete_snapshot", lambda rid: {"SnapshotId": rid}),
}


class PlannedAction(BaseModel):
    recommendation: Recommendation
    allowed: bool
    reason: str


class RemediationPlan(BaseModel):
    actions: list[PlannedAction]

    @property
    def approved(self) -> list[PlannedAction]:
        return [a for a in self.actions if a.allowed]

    @computed_field
    @property
    def approved_monthly_savings(self) -> float:
        return round(sum(a.recommendation.estimated_monthly_savings for a in self.approved), 2)


class ExecutionResult(BaseModel):
    resource_id: str
    action: ActionType
    status: str
    message: str = ""


def build_plan(
    recs: list[Recommendation], resources: list[Resource], guardrails: Guardrails
) -> RemediationPlan:
    index = {r.resource_id: r for r in resources}
    actions: list[PlannedAction] = []
    approved = 0
    for rec in recs:
        decision = guardrails.evaluate(rec, index.get(rec.resource_id))
        allowed, reason = decision.allowed, decision.reason
        if allowed and approved >= guardrails.max_actions:
            allowed, reason = False, f"over the limit of {guardrails.max_actions} actions per run"
        approved += allowed
        actions.append(PlannedAction(recommendation=rec, allowed=allowed, reason=reason))
    return RemediationPlan(actions=actions)


def execute_plan(
    plan: RemediationPlan,
    client_for_region: Callable[[str], Any],
    guardrails: Guardrails,
    dry_run: bool = True,
) -> list[ExecutionResult]:
    if not dry_run:
        guardrails.assert_can_write()
    results: list[ExecutionResult] = []
    for planned in plan.approved:
        rec = planned.recommendation
        call = EC2_CALLS.get(rec.action)
        if call is None:
            results.append(
                ExecutionResult(
                    resource_id=rec.resource_id,
                    action=rec.action,
                    status="manual",
                    message="needs a human change",
                )
            )
            continue
        method, params = call
        client = client_for_region(rec.region)
        try:
            getattr(client, method)(DryRun=dry_run, **params(rec.resource_id))
            status, message = "applied", ""
        except ClientError as err:
            code = err.response["Error"]["Code"]
            status = "dry-run-ok" if code == "DryRunOperation" else "failed"
            message = err.response["Error"].get("Message", code)
        results.append(
            ExecutionResult(
                resource_id=rec.resource_id, action=rec.action, status=status, message=message
            )
        )
    return results
