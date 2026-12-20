# Campaign 4F.13 — Trust-Boundary Hardening (Bounded)

## Baseline reproduced (4F.12 commit 22e1f04)
- `test_protected_state_mutation.py`: 11/11 PASS (reproduced).
- SHA256 manifest fixed to exclude `__pycache__`/`.pyc`.

## Demonstrated bypass (confirmed)
Caller can create own `AuthLedger`, register own auth, pass it to `promote_candidate()` => state mutation succeeds. (Reproduced in audit.)

## Hardening implemented
`experiments/campaign4f13/hardened_state_mutation.py`:
- No `ledger` object parameter (accepts `ledger_path`; boundary opens it).
- Requires trusted HMAC key (`CAIN42_TRUSTED_AUTH_KEY_PATH` / key_path) outside caller control.
- Verifies signed auth record (HMAC-SHA256) + exact bindings (operation/experiment/config_hash/source_commit).
- Consumes auth in ledger before mutation; fail-closed.

## Tests (runtime)
`test_hardened.py`: 6/6 PASS (missing_key_fail_closed, invalid_signature_fail_closed, no_ledger_object_param, valid_authorized_succeeds, replay_fail_closed, binding_mismatch_fail_closed).

## Limits (NOT PASS for universal/independent auth)
- Key custody is an environment assumption (local key file path) — NOT external custody/independent approval.
- No integration into existing production CAIN-42 mutation callers (bounded increment; one protected op).
- No concurrent process race test added here (sequential/restart covered).
- Threat model: compromised process with key access can still authorize.

Verdict: **PARTIAL**.
