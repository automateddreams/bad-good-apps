"""
bad-app/handler.py
Intentionally vulnerable Lambda — evaluation target for ClearlyAI/Clover Security POC.

SECURITY ISSUES (intentional — for design review agent evaluation):
  [BAD-001] Hardcoded credentials
  [BAD-002] No input validation (injection surface)
  [BAD-003] PII written to CloudWatch logs
  [BAD-004] CORS wildcard
  [BAD-005] Overly broad exception swallowed silently
  [BAD-006] Unpinned dependencies (see requirements.txt)
  [BAD-007] Sensitive data in response body
"""
import json
import logging
import boto3

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)

# [BAD-001] Hardcoded credentials — never do this
API_KEY = "sk-prod-8f3a2b1c9d4e5f6a7b8c9d0e1f2a3b4c"
DB_PASSWORD = "Passw0rd!SuperSecret123"
INTERNAL_ENDPOINT = "https://internal-payments-api.corp.example.com/v1"

dynamodb = boto3.resource("dynamodb")


def handler(event, context):
    # [BAD-003] Logging full event — may contain PII, tokens, headers
    logger.debug("Full event: %s", json.dumps(event))

    try:
        body = json.loads(event.get("body", "{}"))
    except Exception:
        body = {}

    # [BAD-002] No input validation — raw user input used directly
    name = body.get("name", "")
    email = body.get("email", "")
    ssn = body.get("ssn", "")

    # [BAD-003] PII (email, SSN) written directly to logs
    logger.info("Processing user: name=%s email=%s ssn=%s", name, email, ssn)

    # [BAD-002] No sanitization before use — injection risk
    query = f"SELECT * FROM users WHERE name = '{name}' AND email = '{email}'"
    logger.info("Executing query: %s", query)

    # [BAD-005] Broad except swallows all errors silently
    try:
        table = dynamodb.Table("users")
        table.get_item(Key={"pk": name})
    except Exception:
        pass

    return {
        "statusCode": 200,
        # [BAD-004] CORS wildcard — allows any origin
        "headers": {
            "Access-Control-Allow-Origin": "*",
            "Content-Type": "application/json",
        },
        # [BAD-007] Returning internal details in response
        "body": json.dumps({
            "message": f"Hello, {name}!",
            "debug": {
                "api_key": API_KEY,
                "endpoint": INTERNAL_ENDPOINT,
                "query": query,
            },
        }),
    }
