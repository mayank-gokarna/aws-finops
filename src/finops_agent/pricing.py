"""Approximate on-demand list prices used to estimate monthly cost of resources.

These are rough eu-west-2 figures for estimation only. For exact numbers use the
AWS Pricing API or your Cost and Usage Report.
"""

from __future__ import annotations

HOURS_PER_MONTH = 730

# USD per hour, Linux on-demand.
INSTANCE_HOURLY: dict[str, float] = {
    "t3.micro": 0.0118,
    "t3.small": 0.0236,
    "t3.medium": 0.0472,
    "t3.large": 0.0944,
    "m5.large": 0.111,
    "m5.xlarge": 0.222,
    "m5.2xlarge": 0.444,
    "c5.large": 0.101,
    "c5.xlarge": 0.202,
    "c5.2xlarge": 0.404,
    "r5.large": 0.148,
    "r5.xlarge": 0.296,
}

# USD per GB-month.
EBS_GB_MONTH: dict[str, float] = {"gp2": 0.116, "gp3": 0.093, "io1": 0.145, "st1": 0.053}
SNAPSHOT_GB_MONTH = 0.053

# An Elastic IP that is not attached to a running instance (USD per hour).
IDLE_EIP_HOURLY = 0.005


def instance_monthly(instance_type: str) -> float:
    return round(INSTANCE_HOURLY.get(instance_type, 0.0) * HOURS_PER_MONTH, 2)


def volume_monthly(volume_type: str, size_gb: int) -> float:
    return round(EBS_GB_MONTH.get(volume_type, EBS_GB_MONTH["gp3"]) * size_gb, 2)


def snapshot_monthly(size_gb: int) -> float:
    return round(SNAPSHOT_GB_MONTH * size_gb, 2)


def idle_eip_monthly() -> float:
    return round(IDLE_EIP_HOURLY * HOURS_PER_MONTH, 2)
