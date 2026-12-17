"""Cost data providers and a factory that picks one from settings."""

from __future__ import annotations

from finops_agent.config import Settings
from finops_agent.providers.base import CostProvider
from finops_agent.providers.mock import MockProvider

__all__ = ["CostProvider", "MockProvider", "get_provider"]


def get_provider(settings: Settings) -> CostProvider:
    if settings.provider == "aws":
        # Imported lazily so the mock path never needs AWS credentials.
        from finops_agent.providers.aws import AwsProvider

        return AwsProvider(regions=settings.regions, profile=settings.aws_profile)
    return MockProvider()
