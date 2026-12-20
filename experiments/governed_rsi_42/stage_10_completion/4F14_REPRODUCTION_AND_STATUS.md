# 4F.14 Reproduction and Status

Reproduced against current implementation: same-privilege caller controlling process env can redirect CAIN42_TRUSTED_LEDGER_PATH / CAIN42_TRUSTED_AUTH_KEY_PATH to attacker-controlled resources and satisfy checks. Signature/replay/binding checks hold; trust-root control is the bypass.

Status: **UNRESOLVED**. Mitigation requires external privilege separation / independent key custody / OS-level protected config.
