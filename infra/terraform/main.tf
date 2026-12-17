terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = {
      project      = "aws-finops-agent"
      "managed-by" = "terraform"
    }
  }
}

data "aws_iam_policy_document" "assume" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "AWS"
      identifiers = var.trusted_principal_arns
    }
  }
}

# Everything the agent needs to analyse costs. No write permissions.
data "aws_iam_policy_document" "read_only" {
  statement {
    sid = "CostData"
    actions = [
      "ce:GetCostAndUsage",
      "ce:GetCostForecast",
      "ce:GetDimensionValues",
      "compute-optimizer:GetEC2InstanceRecommendations",
    ]
    resources = ["*"]
  }
  statement {
    sid = "Inventory"
    actions = [
      "ec2:DescribeInstances",
      "ec2:DescribeVolumes",
      "ec2:DescribeAddresses",
      "ec2:DescribeSnapshots",
      "cloudwatch:GetMetricStatistics",
    ]
    resources = ["*"]
  }
}

resource "aws_iam_role" "finops_agent" {
  name                 = "${var.name_prefix}-agent"
  assume_role_policy   = data.aws_iam_policy_document.assume.json
  max_session_duration = 3600
}

resource "aws_iam_role_policy" "read_only" {
  name   = "finops-read-only"
  role   = aws_iam_role.finops_agent.id
  policy = data.aws_iam_policy_document.read_only.json
}
