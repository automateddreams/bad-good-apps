output "api_endpoint" {
  description = "API Gateway base URL"
  value       = aws_apigatewayv2_api.this.api_endpoint
}

output "good_app_url" {
  description = "POST endpoint for good-app"
  value       = "${aws_apigatewayv2_api.this.api_endpoint}/good"
}

output "bad_app_url" {
  description = "POST endpoint for bad-app"
  value       = "${aws_apigatewayv2_api.this.api_endpoint}/bad"
}

output "good_app_function_name" {
  value = module.good_app.function_name
}

output "bad_app_function_name" {
  value = module.bad_app.function_name
}
