from datetime import date

import boto3
from botocore.stub import Stubber

from finops_agent.providers.aws_costs import fetch_daily_costs

START, END = date(2026, 12, 1), date(2026, 12, 3)


def _params(token=None):
    params = {
        "TimePeriod": {"Start": "2026-12-01", "End": "2026-12-03"},
        "Granularity": "DAILY",
        "Metrics": ["UnblendedCost"],
        "GroupBy": [{"Type": "DIMENSION", "Key": "SERVICE"}],
    }
    if token:
        params["NextPageToken"] = token
    return params


def _result(day, service, amount):
    return {
        "TimePeriod": {"Start": day, "End": day},
        "Groups": [
            {"Keys": [service], "Metrics": {"UnblendedCost": {"Amount": amount, "Unit": "USD"}}}
        ],
    }


def test_fetch_daily_costs_follows_pagination():
    ce = boto3.client(
        "ce", region_name="us-east-1", aws_access_key_id="x", aws_secret_access_key="x"
    )
    with Stubber(ce) as stub:
        stub.add_response(
            "get_cost_and_usage",
            {"ResultsByTime": [_result("2026-12-01", "Amazon S3", "1.50")], "NextPageToken": "p2"},
            _params(),
        )
        stub.add_response(
            "get_cost_and_usage",
            {"ResultsByTime": [_result("2026-12-02", "AWS Lambda", "0.25")]},
            _params("p2"),
        )
        points = fetch_daily_costs(ce, START, END)

    assert [(p.day, p.service, p.amount) for p in points] == [
        (date(2026, 12, 1), "Amazon S3", 1.5),
        (date(2026, 12, 2), "AWS Lambda", 0.25),
    ]
