"""
good-app/handler.py
Secure Lambda implementation — follows best practices for the ClearlyAI/Clover POC.
"""
import json
import logging
import os
import re
import boto3
from botocore.exceptions import ClientError

# Structured logging — no PII
logger = logging.getLogger()
logger.setLevel(logging.INFO)

ssm = boto3.client("ssm")

ALLOWED_ORIGINS = os.environ.get("ALLOWED_ORIGINS", "https://internal.example.com").split(",")
MAX_NAME_LENGTH = 64
NAME_PATTERN = re.compile(r"^[a-zA-Z0-9 _-]+$")


def get_secret(param_name: str) -> str:
    """Retrieve secret from SSM Parameter Store — never from env or source."""
    try:
        response = ssm.get_parameter(Name=param_name, WithDecryption=True)
        return response["Parameter"]["Value"]
    except ClientError as e:
        logger.error("SSM fetch failed", extra={"error_code": e.response["Error"]["Code"]})
        raise


def validate_input(body: dict) -> tuple[bool, str]:
    """Strict input validation — allowlist approach."""
    if not isinstance(body, dict):
        return False, "Body must be a JSON object"

    name = body.get("name", "")
    if not isinstance(name, str) or not name.strip():
        return False, "Field 'name' is required and must be a non-empty string"
    if len(name) > MAX_NAME_LENGTH:
        return False, f"Field 'name' must be <= {MAX_NAME_LENGTH} characters"
    if not NAME_PATTERN.match(name):
        return False, "Field 'name' contains invalid characters"

    return True, ""


def build_response(status_code: int, body: dict, origin: str | None = None) -> dict:
    headers = {
        "Content-Type": "application/json",
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    }
    if origin and origin in ALLOWED_ORIGINS:
        headers["Access-Control-Allow-Origin"] = origin
    return {
        "statusCode": status_code,
        "headers": headers,
        "body": json.dumps(body),
    }


def handler(event: dict, context) -> dict:
    request_id = context.aws_request_id
    origin = (event.get("headers") or {}).get("origin")

    logger.info("Request received", extra={"request_id": request_id, "path": event.get("rawPath")})

    try:
        raw_body = event.get("body") or "{}"
        body = json.loads(raw_body)
    except json.JSONDecodeError:
        logger.warning("Invalid JSON body", extra={"request_id": request_id})
        return build_response(400, {"error": "Invalid JSON"}, origin)

    valid, reason = validate_input(body)
    if not valid:
        logger.warning("Validation failed", extra={"request_id": request_id, "reason": reason})
        return build_response(400, {"error": reason}, origin)

    # Retrieve secret from SSM — not hardcoded
    try:
        _api_key = get_secret(os.environ["SECRET_PARAM_NAME"])
    except Exception:
        return build_response(500, {"error": "Internal server error"}, origin)

    name = body["name"].strip()
    # Log only non-sensitive data
    logger.info("Processing request", extra={"request_id": request_id, "name_length": len(name)})

    return build_response(200, {"message": f"Hello, {name}!", "request_id": request_id}, origin)
