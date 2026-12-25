# External Replication Package (RSI-X)

**Status:** EXTERNAL_REPLICATION_PENDING — no independent external replication has been verified (count = 0).  
**Claim boundary:** This package enables replication attempts; it does not constitute replication.

## What to replicate (primary target)
Replicate the preregistered higher-order protocol result (synthetic scope) and report agreement/disagreement:

- Protocol prereg: `experiments/higher_order_protocol_2026-12-20/PREREGISTRATION.md`
- Report: `experiments/higher_order_protocol_2026-12-20/REPORT.md`
- Raw runs: `experiments/higher_order_protocol_2026-12-20/raw/run_1..run_5/`
- Independent recompute (local, same-repo implementation): `experiments/higher_order_protocol_2026-12-20/independent_eval.py`

Primary metric: second-order policy-yield delta (G5 vs frozen G0, equal compute) as defined by prereg/protocol.  
Also report first-order delta, compounding after G1, and any instability across reruns.

## What counts as “independent external replication” (strict)
A replication counts only if:
1. Run by an independent third party (not CAIN-42/FIRME AI authoring team, not the same agent session).
2. Executed in an independently controlled environment.
3. Uses the published protocol/commit and records commit SHA, environment, commands, seeds, outputs.
4. Recomputes primary metric from raw outputs (independent evaluation path preferred).
5. Publishes a signed/attributed report with raw artifacts and deviations.
6. Clearly states PASS/PARTIAL/FAIL/INCONCLUSIVE against preregistered criteria.

Not counted: internal rerun, same-author rerun, AI agent rerun in same environment, checksum-only check, endorsement without execution.

## How to run (local)
```bash
git clone https://github.com/cainstudio/cain-42-rsi-x.git
cd cain-42-rsi-x
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
python3 experiments/higher_order_protocol_2026-12-20/independent_eval.py
# Full rerun (mutates/creates outputs in target dir):
# python3 -B run_rsix.py run --approver local-dev --out /tmp/rsix_rerun
```

## Required replication report fields
- Replicator identity/affiliation (with consent) + independence statement
- Date/time (UTC), environment (OS, CPU, Python version), hardware
- Repo URL + exact commit SHA
- Commands executed
- Raw outputs / hashes
- Recomputed primary/secondary metrics
- Comparison to published values
- Deviations
- Verdict: REPRODUCED / PARTIALLY REPRODUCED / NOT REPRODUCED / INCONCLUSIVE
- Evidence links

## Submission
Open a GitHub issue or PR in this repo titled `External replication report: <org/person> - <date>` including the report and raw artifacts (or hashes + storage link). Do not include secrets.

## Current verified external replications
- Count: **0**
- Reports: none verified.
