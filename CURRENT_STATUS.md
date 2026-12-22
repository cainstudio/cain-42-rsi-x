# Current Status (RSI-X)

**Date:** 2026-12-19 (last evidence package update committed locally; see git history for commit timestamp)  
**AGI: NOT ESTABLISHED | RSI: EXPERIMENTAL | FULL RSI: NOT ESTABLISHED**  
**Current generation reached:** G10  
**Independent external replications:** 0


## Campaign 4F.11 (2026-12-22) — governance receipt lifecycle (local)
## Campaign 4F.11 (2026-12-22) — governance receipt lifecycle (local)
- Implemented local governance primitives: signed authorization receipts (HMAC-SHA256), hash-chained audit ledger + Merkle inclusion proofs, default-deny execution gateway, atomic single-use consumption, revocation/expiry/payload-binding checks (`governance/`).
- Wired fail-closed runner guard into known experiment runners (`run_rsix.py`, `run_campaign2.py`, `run_campaign3.py`, `run_campaign4_dev_pilot.py`, campaign4b/c runners): missing receipt => denied (exit 2).
- Local adversarial tests: 16/16 PASS (`experiments/campaign4f11/governance_tests.txt`). Offline verifier/tamper baseline restored to PASS after legitimate checksum refresh.
- **NOT ESTABLISHED:** external KMS/HSM key custody, independent external approver/quorum, full protected-action inventory, OS isolation, confirmatory RSI runs under this system, improver-improvement closure, independent external replication. **RSI-X remains NOT CLOSED.**

## Stage 19 closure audit (2026-12-22)
- Closure-audit package added: `stage19/` (preregistration, independent recompute, closure matrix, final report).
- Independent recompute (stdlib-only, no campaign imports) confirmed key arithmetic for C2/C3/compounding/transfer.
- Verifier integrity finding: existing `verification/SHA256SUMS.txt` is stale for 5 files; offline verifier and tamper baseline fail (preserved).
- Verdict: **NOT CLOSED**. Second-order RSI NOT SUPPORTED. Full RSI loop NOT demonstrated. External replication NOT ESTABLISHED.

## Plain-language summary
RSI-X is a small, local, synthetic-harness research system that tries to improve how it searches for solver mechanisms. It produced a real measured solver improvement from G0 to G1/G5/G10 on a sealed synthetic suite and preserved generation lineage/evidence. It did **not** demonstrate statistically supported second-order self-improvement (the improver becoming reliably better at improving), and it did **not** show sustained compounding across generations. Transfer gains were observed on synthetic task-family shifts, not real-world domains.

## What is supported by evidence in this repo
- Runnable source code and G0–G10 immutable generation snapshots exist. ([generations/](generations/), [improver/](improver/))
- G10 sealed mean quality (0.5723) > G0 (0.4584) on the original synthetic sealed suite (5 seeds). ([results/statistics/generational_comparison_g0_g10.json](results/statistics/generational_comparison_g0_g10.json))
- The holdout gate rejected some dev-positive candidates (plateau diagnosis). ([reports/PLATEAU_DIAGNOSIS.md](reports/PLATEAU_DIAGNOSIS.md))
- Invention candidates were grammar-synthesized, AST/sandbox-validated, and logged with provenance. ([inventions/INVENTION_PROVENANCE.json](inventions/INVENTION_PROVENANCE.json))
- Offline verifier and tamper tests pass locally. ([verification/offline_verifier.py](verification/offline_verifier.py), [verification/tamper_tests/tamper_test.py](verification/tamper_tests/tamper_test.py))

## What is NOT established
- No statistically supported second-order RSI: 30-episode confirmatory delta +0.00525, 95% CI [-0.02055, 0.03087], p=0.332 (inconclusive). ([experiments/campaign2/second_order_campaign2.json](experiments/campaign2/second_order_campaign2.json))
- No sustained compounding: G1 jump then plateau; small late G10 gain; no repeated multi-generation compounding. ([experiments/campaign2/compounding_g0_g10.json](experiments/campaign2/compounding_g0_g10.json))
- No real-world/cross-domain transfer proof: transfer is within synthetic task families only. ([experiments/campaign2/cross_domain_transfer.json](experiments/campaign2/cross_domain_transfer.json))
- No independent external replication (0). Local PASS is not independent replication.
- No AGI, no full RSI.

## Evidence states used
- **Locally verified**: checked by included verifier/tamper tests in this environment.
- **Published**: present in this GitHub repository commit.
- **Independently reproduced**: reproduced by an independent operator/environment (none documented).
- **Unverified**: not checked/reproduced.
