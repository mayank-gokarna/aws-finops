output "agent_role_arn" {
  description = "Role to assume when running the agent with FINOPS_PROVIDER=aws"
  value       = aws_iam_role.finops_agent.arn
}

output "remediation_enabled" {
  description = "Whether write permissions were granted"
  value       = var.enable_remediation
}

output "budget_name" {
  description = "Name of the monthly cost budget"
  value       = aws_budgets_budget.monthly.name
}
