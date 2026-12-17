"""Runtime configuration, loaded from FINOPS_* environment variables or a .env file."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="FINOPS_", env_file=".env", extra="ignore")

    # Data source: "mock" runs fully offline, "aws" reads your account.
    provider: Literal["mock", "aws"] = "mock"
    regions: list[str] = Field(default_factory=lambda: ["eu-west-2"])
    aws_profile: str | None = None

    # LLM settings (ANTHROPIC_API_KEY is read by the Anthropic SDK itself).
    model: str = "claude-sonnet-5-5"
    max_turns: int = Field(default=8, ge=1, le=30)
    max_tokens: int = Field(default=2048, ge=256)

    # Analysis thresholds.
    anomaly_threshold: float = Field(default=3.0, gt=0)
    anomaly_window_days: int = Field(default=14, ge=3)
    anomaly_min_impact: float = Field(default=10.0, ge=0)
    idle_cpu_threshold: float = Field(default=5.0, ge=0, le=100)
    snapshot_max_age_days: int = Field(default=90, ge=1)
    required_tags: list[str] = Field(
        default_factory=lambda: ["owner", "cost-center", "environment"]
    )

    # Guardrails.
    allow_writes: bool = False
    protected_tag: str = "finops:protected"
    max_actions_per_run: int = Field(default=10, ge=1)


@lru_cache
def get_settings() -> Settings:
    return Settings()
