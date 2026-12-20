# Authorization Security Report

## Implemented
- Registry-level fail-closed validation in `experiments/campaign4d/RESEARCH_CONTROLLER.py`.
- Adversarial tests for unauthorized confirmatory/published/invalid-state transitions.

## Not implemented / gap
- No execution-boundary authorization token/key enforcement in actual experiment runners.
- A manually edited registry could still be misleading if not validated; therefore controller validation must be required in CI/publish gates.
- Self-authorization prevention is policy-level, not cryptographic.

## Threat model (minimal)
- Accidental/malicious state escalation in registry: mitigated by validator.
- Unauthorized confirmatory execution in runner: NOT MITIGATED (no runner gate).
- Tampered evidence artifacts: partially mitigated by SHA256/verifiers.
