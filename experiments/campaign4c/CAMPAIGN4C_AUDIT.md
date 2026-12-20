# Campaign 4C Audit

## Scope audited (local + remote-verified references)
- Campaign 3 artifacts: reproduced (verifier PASS; full rerun matched saved results). Key result: G9 vs G0 +0.021264, CI [-0.009066,+0.050186], p=0.08525, INCONCLUSIVE/NOT SUPPORTED; selected within random-policy range.
- Campaign 4 (local dev pilot): guided worse than random on holdout (delta -0.01406, CI [-0.04360,0.01181], N=10) NO_CREDIBLE_ADVANTAGE_REDESIGN.
- Campaign 4 (published diagnostic reference): PDE vs RPS +0.00278 CI [-0.01256,0.02299], win 2/5, REDESIGN.
- Campaign 4B instrumented (N=5): PDE-RPS +0.00679 CI [-0.01374,+0.03150], p=0.259, win 0.4, REDESIGN; shrinkage PDE 0.0283 vs RPS 0.0735 (diagnostic).
- Campaign 4B frozen dev (N=20, prereg SHA 339304da58ed364d444d1adf6db1cd925fb5bc6762e06bea7614b89032bad095): rel-base +0.01527 CI [-0.01501,+0.04770], rel-random +0.02604 CI [-0.00497,+0.05423], 10 promoted/10 rejected, DEV_NOT_CONFIRMED_NO_PROMOTION.
- v2 bundle verifier: 65/65 PASS (remote campaign4b-dev-evidence-2026-12-20). Top-level quick_verify fails due README checksum mismatch (packaging integrity issue).

## Discrepancies
- Top-level README checksum mismatch on remote campaign4b-dev-evidence branch (verification/SHA256SUMS expects 0fc7..., actual b3b2...).
- Bootstrap CI minor variance across recomputations when seed not fixed identically (means/deltas match).
- Multiple Campaign 4B dev packages exist (N=5 instrumented, N=20 frozen); must not be merged into one claim.

## Claim-to-artifact map (high level)
| Claim | Artifact |
|---|---|
| C3 reproducible | experiments/campaign3/verification.json, manifest_sha256.json |
| C4B frozen prereg | experiments/campaign4b/CAMPAIGN4B_PREREGISTRATION_FROZEN_DEV.json |
| C4B frozen dev results | experiments/campaign4b/dev_trials.json, dev_summary.json |
| C4B instrumented pilot | experiments/campaign4b/dev_pilot_instrumented_results.json |
| v2 verifier pass | experiments/v2_evidence_driven_selfmod/verification/offline_verifier.py output |
