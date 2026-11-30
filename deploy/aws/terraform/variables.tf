# Nothing here names an account, a region or a person. The three variables with
# no default are the ones you must supply yourself.

variable "region" {
  description = "AWS region. Pick one that holds none of your other resources."
  type        = string
}

variable "api_allowed_cidrs" {
  description = "CIDRs allowed to reach the public Kubernetes API, e.g. your own address as a /32."
  type        = list(string)
}

variable "budget_email" {
  description = "Address that receives the AWS Budgets alerts."
  type        = string
}

variable "name" {
  description = "Prefix for every resource this stack creates."
  type        = string
  default     = "praxis"
}

variable "kubernetes_version" {
  description = "EKS version. OpenChoreo v1.3.x needs 1.34 or newer."
  type        = string
  default     = "1.36"
}

variable "vpc_cidr" {
  description = "CIDR of the new VPC."
  type        = string
  default     = "10.42.0.0/16"
}

variable "node_instance_types" {
  description = "Several similar types, so a Spot pool that runs dry in one still fills."
  type        = list(string)
  default     = ["m5.xlarge", "m5a.xlarge", "m6i.xlarge", "m6a.xlarge"]
}

variable "node_desired" {
  description = "Nodes to run. OpenChoreo's four planes need roughly three of this size."
  type        = number
  default     = 3
}

variable "node_max" {
  description = "Upper bound for the node group."
  type        = number
  default     = 4
}

variable "budget_usd" {
  description = "Monthly cost limit that the alarm watches."
  type        = number
  default     = 15
}

variable "github_repository" {
  description = "owner/name of the repository allowed to assume the CI role."
  type        = string
}

variable "github_ref" {
  description = "Git ref allowed to assume the CI role."
  type        = string
  default     = "refs/heads/main"
}

variable "create_github_oidc_provider" {
  description = "Set false when the account already has the GitHub OIDC provider (only one per account)."
  type        = bool
  default     = true
}
