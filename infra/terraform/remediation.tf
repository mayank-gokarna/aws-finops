# Optional write permissions for `finops remediate --apply`.
# Off by default; resources tagged finops:protected=true are denied explicitly.

data "aws_iam_policy_document" "remediation" {
  statement {
    sid = "Remediate"
    actions = [
      "ec2:StopInstances",
      "ec2:DeleteVolume",
      "ec2:ReleaseAddress",
      "ec2:DeleteSnapshot",
    ]
    resources = ["*"]
  }
  statement {
    sid       = "ProtectTaggedResources"
    effect    = "Deny"
    actions   = ["ec2:*"]
    resources = ["*"]
    condition {
      test     = "StringEquals"
      variable = "aws:ResourceTag/finops:protected"
      values   = ["true"]
    }
  }
}

resource "aws_iam_role_policy" "remediation" {
  count  = var.enable_remediation ? 1 : 0
  name   = "finops-remediation"
  role   = aws_iam_role.finops_agent.id
  policy = data.aws_iam_policy_document.remediation.json
}
