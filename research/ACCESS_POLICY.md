# Evidence Access Policy (Public/Private/Redacted)

## Principle
Publish evidence required to substantiate public claims. Do not publish secrets or confidential material.

## Matrix

| Class | Examples | Default | Notes |
|---|---|---:|---|
| Public | Source code (non-secret), schemas, manifests, verifier/tamper tests, preregistration, task defs, raw/derived research outputs that are safe, reproduction scripts, audit docs, claim registry | PUBLISH | Must be hash-bound in manifests |
| Public (redacted) | Logs/configs containing paths/tokens/identifiers | PUBLISH REDACTED | Remove secrets/PII; record redaction |
| Private | API keys, signing keys, credentials, `.git-credentials`, tokens, private infra configs | NEVER PUBLISH | Scan before commit/push |
| Confidential | Withheld engine source, proprietary unpublished research archives, sensitive customer data | DO NOT PUBLISH | Disclose existence/impact in WITHHELD_COMPONENTS.json |
| Generated sensitive | Worker env dumps, core dumps, secrets in CI logs | NEVER PUBLISH | CI must mask/disable |

## Rules
- No private keys, credentials, tokens, or secret material in git.
- No dashboard-only numbers; portal claims must resolve to commit+artifact+sha256+verification result+level.
- Withheld items must be listed with reason and claim impact.
- Historical frozen records are immutable; new studies are separate preregistered records.
