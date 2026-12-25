# RSIX Stage 20.35–20.42 Research Roadmap (DRAFT)

Status: DRAFT RESEARCH ARTIFACT (read-only reanalysis of existing evidence; no new campaigns run)
Date: 2026-12-25
Author: session (automated analysis)
Scope commit (evidence source): db1ed59be0bcd354fc8a334caa2c382a80d37433 (research/b731b1)
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## Guiding rule
Each stage produces a falsifiable artifact or a governance control. No stage claims RSI/AGI/Level E. Confirmatory campaigns require signed authorization receipts.

## Stage 20.35 — Diagnostic closure (DONE as design/reanalysis)
- Deliver: power audit, bottleneck analysis, confirmatory prereg draft, campaign-authorization design.
- Gate: artifacts reproducible from frozen evidence; no frozen artifact modified.
- Status: COMPLETE (read-only).

## Stage 20.36 — Metric validity fix (engineering, authorized)
- Implement validated-yield metric alongside in-sample (M1): discovery on dev, score on disjoint holdout.
- Add determinism/replay test for metric.
- Dev-only calibration run (authorized, receipted) to measure validated SD_diff and in-sample vs validated correlation on frozen G0.
- Gate: metric unit tests pass; calibration artifact produced; no confirmatory claim.

## Stage 20.37 — Campaign governance binding (engineering, authorized)
- Implement I1-I6 (receipt schema, gateway enforcement on campaign entrypoints, nonce/expiry, execution receipt, verifier, adversarial tests).
- Gate: adversarial tests pass; dry-run dev action blocked without receipt and succeeds with valid test receipt; independent verifier PASS.

## Stage 20.38 — Preregistered dev sensitivity study (authorized dev run)
- Run N>=100 paired dev episodes (G0 vs random_edit vs best-known policy) using validated metric to estimate SD_diff_validated and realistic MDE.
- Output: `dev_sensitivity.json` + updated preregistration with final N.
- Gate: no confirmatory claim; decision rule pre-committed.

## Stage 20.39 — Confirmatory second-order test (authorized confirmatory run)
- Execute frozen prereg (N per 20.38) with drand beacon, gateway receipt, equal compute, validated metric.
- Gate: PASS/FAIL/INCONCLUSIVE per prereg. Independent verification required before "supported" label.

## Stage 20.40 — Representation/compounding intervention
- If PASS: test compounding over >=3 generations with validated metric and holdout gates (M3/M4).
- If FAIL/inconclusive with adequate power: implement one structural representation change (M3) behind preregistered A/B.
- Gate: sustained multi-generation gain on validated metric; no regression.

## Stage 20.41 — Transfer and robustness
- Evaluate on held-out synthetic task families not used in dev/selection; adversarial/noise tasks.
- Gate: transfer gain > preregistered minimum; no governance bypass.

## Stage 20.42 — Independent replication package
- Package sanitized evidence, verifier, protocol hashes, and reproduction instructions. External independent operator runs verifier + replay.
- Gate: at least 1 independent external replication (different operator/machine) with matching result. Still not AGI/established RSI/Level E.

## Priority order
1. 20.36 metric validity (unblocks interpretation)
2. 20.37 governance binding (unblocks trusted execution)
3. 20.38 sensitivity calibration (sizes confirmatory correctly)
4. 20.39 confirmatory validated-metric test (first real second-order evidence)
5. 20.40 compounding/representation
6. 20.41 transfer
7. 20.42 independent replication
