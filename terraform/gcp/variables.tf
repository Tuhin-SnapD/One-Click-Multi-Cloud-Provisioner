# Variable definitions for GCP infrastructure

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  validation {
    condition     = contains(["dev", "staging", "prod"], var.environment)
    error_message = "Environment must be one of: dev, staging, prod"
  }
}

variable "gcp_project_id" {
  description = "GCP Project ID"
  type        = string
}

variable "gcp_region" {
  description = "Optional GCP region override; otherwise selected by environment"
  type        = string
  default     = null
}

variable "gcp_zone" {
  description = "Optional GCP zone override; otherwise selected by environment"
  type        = string
  default     = null
}

variable "vpc_cidr" {
  description = "CIDR block for VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "public_subnet_cidrs" {
  description = "CIDR blocks for public subnets"
  type        = list(string)
  default     = ["10.0.1.0/24", "10.0.2.0/24"]
}

variable "private_subnet_cidrs" {
  description = "CIDR blocks for private subnets"
  type        = list(string)
  default     = ["10.0.10.0/24", "10.0.20.0/24"]
}

variable "enable_nat" {
  description = "Enable Cloud NAT for private subnets"
  type        = bool
  default     = true
}

variable "instance_count" {
  description = "Optional override for the environment's VM instance count"
  type        = number
  default     = null
  validation {
    condition     = var.instance_count == null || var.instance_count > 0
    error_message = "instance_count must be greater than zero when provided."
  }
}

variable "instance_type" {
  description = "Optional override for the environment's GCP machine type"
  type        = string
  default     = null
}

variable "ssh_user" {
  description = "SSH user for instances"
  type        = string
  default     = "ubuntu"
}

variable "ssh_public_key" {
  description = "SSH public key for instances"
  type        = string
  validation {
    condition     = length(trimspace(var.ssh_public_key)) > 0
    error_message = "Provide the matching OpenSSH public key used by Ansible."
  }
}

variable "ssh_allowed_cidrs" {
  description = "CIDR ranges allowed to SSH to instances; use your public IP with /32"
  type        = list(string)
  default     = []
  validation {
    condition     = length(var.ssh_allowed_cidrs) > 0 && alltrue([for cidr in var.ssh_allowed_cidrs : can(cidrnetmask(cidr))])
    error_message = "Provide at least one valid, restricted SSH source CIDR."
  }
}

variable "monitoring_allowed_cidrs" {
  description = "CIDR ranges allowed to open the Prometheus UI"
  type        = list(string)
  default     = []
  validation {
    condition     = alltrue([for cidr in var.monitoring_allowed_cidrs : can(cidrnetmask(cidr))])
    error_message = "monitoring_allowed_cidrs must contain only valid CIDR ranges."
  }
}

variable "enable_db" {
  description = "Enable Cloud SQL database"
  type        = bool
  default     = false
}

variable "db_instance_tier" {
  description = "Optional override for the environment's Cloud SQL tier"
  type        = string
  default     = null
}

variable "db_name" {
  description = "Database name"
  type        = string
  default     = "appdb"
}

variable "db_username" {
  description = "Database master username"
  type        = string
  default     = "appadmin"
}

variable "db_password" {
  description = "Database master password"
  type        = string
  default     = ""
  sensitive   = true
}

