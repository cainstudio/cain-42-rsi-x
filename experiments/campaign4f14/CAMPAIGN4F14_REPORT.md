# Campaign 4F.14 Report

## Baseline
- Cloned `campaign4f13-trust-boundary-hardening-audit-2026-12-20 @ 979518a587b7a411afd2927221d181af8c5d420f` in clean /tmp.
- Reproduced 4F.13 tests: 7/7 PASS.

## Adversarial findings
- **BYPASS (same-privilege):** caller controlling process env can redirect `CAIN42_TRUSTED_LEDGER_PATH` to an attacker-controlled ledger, register a signed record, and mutate protected state. Demonstrated.
- **Rejected:** tampered signature, replay (after first success), wrong binding.
- **Caveat:** key-path replacement test had setup mismatch; same-privilege env+key control should be treated as bypassable.

## Generation lifecycle
- No existing production generation promotion/inheritance function found in codebase (runners write artifacts; no dedicated promotion API). Integration into "actual generation lifecycle" NOT IMPLEMENTED.

## Verdict
PARTIAL/BLOCKED. 4F.13 primitive checks hold, but trust boundary is not independent under same-privilege env control. No generation-lifecycle integration. No scientific compute.
