variable "aws_region" {
  description = "AWS region"
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Deployment environment (dev, staging, prod)"
  type        = string
  default     = "dev"
}

variable "allowed_origins" {
  description = "Comma-separated list of allowed CORS origins for good-app"
  type        = string
  default     = "https://internal.example.com"
}

variable "good_app_api_key" {
  description = "API key stored in SSM for good-app (sensitive)"
  type        = string
  sensitive   = true
}
