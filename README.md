# bad-good-apps

AWS Lambda + API Gateway POC designed to exercise **ClearlyAI** and **Clover Security** design review agents against a deliberately contrasting pair of microservices — one with intentional security weaknesses (`bad-app`) and one following security best practices (`good-app`).

---

## Purpose

This repo serves as a structured evaluation harness for the Living Spec Platform initiative. The two apps expose the same functional surface area (a simple user data API) but differ significantly in their security posture, giving design review agents meaningful signal to detect, flag, and remediate.

---

## Structure

```
bad-good-apps/
├── apps/
│   ├── good-app/          # Secure Lambda implementation (best practices)
│   └── bad-app/           # Intentionally vulnerable Lambda (evaluation target)
├── infra/
│   ├── terraform/         # Root Terraform config (API GW, Lambda, IAM, SSM)
│   └── modules/lambda/    # Reusable Lambda module
├── .github/workflows/     # CI pipeline (lint, scan, deploy)
└── README.md
```

---

## Apps

### good-app
- Input validation and schema enforcement
- Secrets via AWS SSM Parameter Store (no hardcoded values)
- Least-privilege IAM role (resource-scoped)
- Structured JSON logging (no PII in logs)
- Dependency pinning with hash verification
- CORS restricted to known origins

### bad-app
- No input validation (SQLi / injection surface)
- Hardcoded credentials in source
- Overly permissive IAM (`*` actions/resources)
- PII written to CloudWatch logs
- Unpinned dependencies
- CORS wildcard (`*`)

---

## Infrastructure

Terraform provisions:
- API Gateway (HTTP API)
- Lambda functions (Python 3.12)
- IAM roles and policies
- SSM Parameter Store entries (good-app only)
- CloudWatch Log Groups

---

## CI/CD

GitHub Actions pipeline runs on every PR:
1. **Lint** — `cfn-lint` / `tflint`
2. **SAST** — Checkov IaC scan
3. **SCA** — pip-audit dependency check
4. **Deploy** — Terraform plan (main branch only applies)

---

## Evaluation Notes

| Control Area | good-app | bad-app |
|---|---|---|
| Input Validation | ✅ | ❌ |
| Secret Management | ✅ SSM | ❌ Hardcoded |
| IAM Least Privilege | ✅ | ❌ Wildcard |
| PII in Logs | ✅ Scrubbed | ❌ Exposed |
| Dependency Pinning | ✅ | ❌ |
| CORS Policy | ✅ Restricted | ❌ Wildcard |
