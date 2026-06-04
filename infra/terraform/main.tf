terraform {
  required_version = ">= 1.7.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.40"
    }
  }
  # backend "s3" {} — configure per environment
}

provider "aws" {
  region = var.aws_region
  default_tags {
    tags = {
      Project     = "bad-good-apps"
      Environment = var.environment
      ManagedBy   = "terraform"
      Owner       = "platform-security"
    }
  }
}

# ─── good-app ───────────────────────────────────────────────────────────────

module "good_app" {
  source        = "../modules/lambda"
  function_name = "${var.environment}-good-app"
  handler       = "handler.handler"
  runtime       = "python3.12"
  source_dir    = "${path.root}/../../apps/good-app"
  environment_variables = {
    ALLOWED_ORIGINS  = var.allowed_origins
    SECRET_PARAM_NAME = aws_ssm_parameter.api_key.name
  }
  policy_arns = [aws_iam_policy.good_app_ssm.arn]
}

resource "aws_ssm_parameter" "api_key" {
  name  = "/${var.environment}/good-app/api-key"
  type  = "SecureString"
  value = var.good_app_api_key
}

resource "aws_iam_policy" "good_app_ssm" {
  name = "${var.environment}-good-app-ssm"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = ["ssm:GetParameter"]
      # Least privilege — scoped to exact parameter ARN
      Resource = aws_ssm_parameter.api_key.arn
    }]
  })
}

# ─── bad-app ────────────────────────────────────────────────────────────────

module "bad_app" {
  source        = "../modules/lambda"
  function_name = "${var.environment}-bad-app"
  handler       = "handler.handler"
  runtime       = "python3.12"
  source_dir    = "${path.root}/../../apps/bad-app"
  environment_variables = {}
  # [BAD] No scoped policy — uses default broad permissions
  policy_arns = [data.aws_iam_policy.administrator.arn]
}

# [BAD] AdministratorAccess attached to bad-app — wildcard permissions
data "aws_iam_policy" "administrator" {
  arn = "arn:aws:iam::aws:policy/AdministratorAccess"
}

# ─── API Gateway ────────────────────────────────────────────────────────────

resource "aws_apigatewayv2_api" "this" {
  name          = "${var.environment}-bad-good-api"
  protocol_type = "HTTP"
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.this.id
  name        = "$default"
  auto_deploy = true
  access_log_settings {
    destination_arn = aws_cloudwatch_log_group.apigw.arn
  }
}

resource "aws_cloudwatch_log_group" "apigw" {
  name              = "/aws/apigateway/${var.environment}-bad-good-api"
  retention_in_days = 30
}

resource "aws_apigatewayv2_integration" "good_app" {
  api_id                 = aws_apigatewayv2_api.this.id
  integration_type       = "AWS_PROXY"
  integration_uri        = module.good_app.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_integration" "bad_app" {
  api_id                 = aws_apigatewayv2_api.this.id
  integration_type       = "AWS_PROXY"
  integration_uri        = module.bad_app.invoke_arn
  payload_format_version = "2.0"
}

resource "aws_apigatewayv2_route" "good_app" {
  api_id    = aws_apigatewayv2_api.this.id
  route_key = "POST /good"
  target    = "integrations/${aws_apigatewayv2_integration.good_app.id}"
}

resource "aws_apigatewayv2_route" "bad_app" {
  api_id    = aws_apigatewayv2_api.this.id
  route_key = "POST /bad"
  target    = "integrations/${aws_apigatewayv2_integration.bad_app.id}"
}
