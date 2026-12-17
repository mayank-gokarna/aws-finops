variable "region" {
  description = "Region for regional resources"
  type        = string
  default     = "eu-west-2"
}

variable "name_prefix" {
  description = "Prefix for resource names"
  type        = string
  default     = "finops"
}

variable "trusted_principal_arns" {
  description = "IAM principals allowed to assume the agent role (e.g. a CI role or SSO role)"
  type        = list(string)
}

variable "enable_remediation" {
  description = "Grant write permissions for guardrailed remediation"
  type        = bool
  default     = false
}

variable "monthly_budget_usd" {
  description = "Monthly cost budget in USD"
  type        = number
  default     = 1000
}

variable "anomaly_alert_usd" {
  description = "Minimum anomaly impact in USD that triggers an alert"
  type        = number
  default     = 50
}

variable "budget_alert_emails" {
  description = "Email addresses for budget and anomaly alerts"
  type        = list(string)
  default     = []
}
