# STAGE25_2 Execution Report

Starting HEAD: 9ee3e3c (verified local=remote)
Status: **PARTIAL**

## Baseline
- Verified 9ee3e3c. Stage 25.1 evidence preserved. Frozen prereg unchanged. Untracked campaign4f10 untouched.

## Inventory
- `experiments/stage25_2/STAGE25_2_OPERATION_INVENTORY.json` (targeted, not proven complete). Includes runners, run_generation/run_all/write_csv, generate_status, ledger.revoke/issuance/consume, crypto primitives excluded with justification.

## Adversarial before/after results
- `experiments/stage25_2/STAGE25_2_ADVERSARIAL_RESULTS.json` / `STAGE25_2_STATE_INTEGRITY.json`
- Summary: {'total': 8, 'pass': 8, 'fail': 0, 'partial': 0}
- Passed (blocked before mutation, state unchanged): write_csv direct no-auth; run_generation direct no-auth; run_all direct no-auth; generate_status direct no-auth; ledger.revoke direct no-auth; run_campaign4_dev_pilot subprocess no-auth; run_rsix subprocess no-auth; replay consumed receipt blocked (state remained CONSUMED).

## Gaps
- Not full 16+ operation matrix across all invocation paths (alias/nested/alternate-import/concurrent for every op not fully covered).
- campaign2/3 subprocess/before-after not fully captured in this harness (legacy guards exist; smokes previously recorded).
- ledger.record_issuance/consume not receipt-bound at API boundary (internal ops).
- No cross-process/distributed concurrency proof.
- Same-process boundary only; no OS isolation/key custody claims.

## Verdict
PARTIAL. No unauthorized mutation observed in tested cases.
