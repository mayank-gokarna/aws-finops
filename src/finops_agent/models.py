"""Typed domain models shared by providers, analysis, tools and agents."""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, computed_field


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ActionType(StrEnum):
    STOP_INSTANCE = "stop_instance"
    RIGHTSIZE_INSTANCE = "rightsize_instance"
    DELETE_VOLUME = "delete_volume"
    RELEASE_ADDRESS = "release_address"
    DELETE_SNAPSHOT = "delete_snapshot"


class CostPoint(BaseModel):
    day: date
    service: str
    amount: float
    currency: str = "USD"


class Resource(BaseModel):
    resource_id: str
    resource_type: str
    region: str
    monthly_cost: float = 0.0
    tags: dict[str, str] = Field(default_factory=dict)
    attributes: dict[str, Any] = Field(default_factory=dict)


class ServiceCost(BaseModel):
    service: str
    amount: float
    share: float


class CostSummary(BaseModel):
    start: date
    end: date
    total: float
    daily_average: float
    by_service: list[ServiceCost]


class Anomaly(BaseModel):
    day: date
    service: str
    amount: float
    expected: float
    z_score: float
    severity: Severity

    @computed_field
    @property
    def impact(self) -> float:
        return round(self.amount - self.expected, 2)


class Forecast(BaseModel):
    method: str
    horizon_days: int
    daily: list[float]
    predicted_total: float
    slope_per_day: float = 0.0


class Recommendation(BaseModel):
    resource_id: str
    resource_type: str
    region: str
    action: ActionType
    title: str
    rationale: str
    estimated_monthly_savings: float
    risk: Severity = Severity.LOW


class TagCompliance(BaseModel):
    required_tags: list[str]
    total: int
    compliant: int
    non_compliant: list[str]
    missing_by_tag: dict[str, int]

    @computed_field
    @property
    def compliance_rate(self) -> float:
        return round(self.compliant / self.total, 3) if self.total else 1.0
