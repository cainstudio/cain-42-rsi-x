# Stage 14 independent verification

Every run below used a **fresh anonymous clone**: `env -i`, an empty HOME, no credential helper, no system git config, and a new empty directory.

```bash
git clone --branch campaign-governed-rsi-stage14-2026-12-21 https://github.com/cainstudio/cain-42-rsi-x repo && cd repo
sha256sum -c experiments/stage_14/EVIDENCE_SHA256SUMS.txt
python3 -I -B experiments/stage_14/verifier/verify14_diag.py . --reexec 6 --with-transfer --with-tests
```

## Run history (all preserved in `verification_logs/`)

| # | Commit | What | Result |
|---|---|---|---|
| 1 | `2c383345` | full verifier (manifest, recomputation, 39/39 validation suite, 6-generation re-execution) | **PASS 19/19**: `VERIFY14_fresh_clone_2c38334.json`, `fresh_clone_console_2c38334.log` |
| 2 | `afbfd588` | remote publication check, `sha256sum -c` of the stage_14 manifest | **FAILED**: `STAGE_14_STATUS.md` hash mismatch. Reproduced in a fresh clone: `REMOTE_CHECK_afbfd58_MANIFEST_FAILED.log` |
| 3 | `84866c62` | full verifier after correcting that manifest entry | **PASS 19/19**: `VERIFY14_fresh_clone_84866c6.json`, `fresh_clone_console_84866c6.log` |
| 4 | final commit (the commit that adds this file) | full verifier against the exact final remote commit | reported in the operator's final report and in the Stage 15 review hand-off. A result cannot be stored inside the commit it verifies without changing that commit. |

## Cause of the run 2 failure (stale manifest)

1. The manifest was built at `2c38334`, and run 1 passed against it.
2. Then, in `afbfd58`, gate rows 8 and 9 of `STAGE_14_STATUS.md` were edited to record that result, without rebuilding the manifest.
3. In addition, `VERIFICATION.md` and `verification_logs/` had been **excluded** from the manifest.

**Repair, in the commit that adds this file:**
- The manifest is regenerated from the exact final files.
- It covers **every** file under `experiments/stage_14/` and `experiments/stage_15_proposal/`, including this file and all verification logs.
- The only exception is `EVIDENCE_SHA256SUMS.txt` itself, which cannot contain its own hash.
- Its integrity is anchored by the git commit hash.

**Limitation.** All runs were by the same operator on the same host. They are not an external replication.

## Final acceptance gate

| # | Requirement | Status |
|---|---|---|
| 1–7 | see `STAGE_14_STATUS.md` | PASS (item 7 as a proposal awaiting review) |
| 8 | All evidence published and independently verifiable | PASS: branch and main updated and checked on the remote |
| 9 | Fresh anonymous clone reproduces offline verification | PASS on runs 1 and 3. Run 4 against the final commit is reported in the final report |

**STAGE 14: COMPLETE as a diagnostic stage.** This is not a positive scientific result: recursive improvement collapses after one cycle, no inheritance effect was resolved, and second-order RSI is NOT SUPPORTED.

- AGI: NOT ESTABLISHED.
- RSI: EXPERIMENTAL.
- LEVEL E: NOT ESTABLISHED.
- Stage 15: PROPOSED, AWAITING HUMAN REVIEW. NO AUTHORIZATION → NO EXECUTION.
