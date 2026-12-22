# Current Status (RSI-X)

**Date:** 2026-12-22 (governance-layer engineering update; prior evidence preserved)  
**AGI: NOT ESTABLISHED | RSI: EXPERIMENTAL | FULL RSI-X LOOP: NOT ESTABLISHED | INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**  
**Current generation reached (historical campaign):** G10  
**Governed demo campaign (new):** G0-G2 under CAIN-42 authorization gateway (local)  
**Independent external replications:** 0


## Governance engineering update (2026-12-22, locally verified)
- Implemented a CAIN-42 governance layer in `governance/`: default-deny policy, Ed25519-signed authorization receipts, hash-chained audit ledger + Merkle roots, execution gateway (fail-closed), revocation, and independent verifier.
- Adversarial governance tests: **31/31 PASS** (`tests_governance/adversarial_test_report.json`). Covered no-receipt execution, forged/modified receipts, payload substitution, replay, expiry/revocation, scope escalation, self-approval, improver governance/trust-root change attempts, missing evidence, resource overrun denial, audit tamper/truncation detection, runtime limit enforcement.
- Governed RSI-X demo run: `experiments/governed_campaign/` (G0-G2) produced signed decisions/receipts in ledger, gateway-enforced execution, resource usage records, and a verified hash chain (46 entries, Merkle root recorded in `governed_run_summary.json`).
- Independent governance verifier PASS on the governed campaign ledger (`verification/governance/independent_governance_verifier.py`).
- **Not established by this update:** full RSI-X scientific closure, second-order improver improvement, causal inheritance proof, independent external replication, HSM-backed key custody, OS-level sandbox/network isolation for hostile code.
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
