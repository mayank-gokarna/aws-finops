"""Cost-allocation tag compliance."""

from __future__ import annotations

from collections.abc import Iterable

from finops_agent.models import Resource, TagCompliance


def check_tags(resources: Iterable[Resource], required: Iterable[str]) -> TagCompliance:
    """Report which resources lack any of the required cost-allocation tags."""
    required = list(required)
    missing_by_tag = {tag: 0 for tag in required}
    non_compliant: list[str] = []
    total = 0
    for r in resources:
        total += 1
        missing = [t for t in required if not r.tags.get(t)]
        for t in missing:
            missing_by_tag[t] += 1
        if missing:
            non_compliant.append(r.resource_id)
    return TagCompliance(
        required_tags=required,
        total=total,
        compliant=total - len(non_compliant),
        non_compliant=non_compliant,
        missing_by_tag=missing_by_tag,
    )
