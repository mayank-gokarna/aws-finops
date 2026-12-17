"""The interface every cost data source implements."""

from __future__ import annotations

from datetime import date
from typing import Protocol, runtime_checkable

from finops_agent.models import CostPoint, Resource


@runtime_checkable
class CostProvider(Protocol):
    """A source of daily cost data and resource inventory."""

    def daily_costs(self, start: date, end: date) -> list[CostPoint]:
        """Daily cost per service for days in [start, end)."""
        ...

    def resources(self) -> list[Resource]:
        """Resources relevant to waste and governance checks."""
        ...
