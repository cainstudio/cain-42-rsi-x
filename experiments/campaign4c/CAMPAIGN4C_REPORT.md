# Campaign 4C Dev Report (instrumented, DEV ONLY)

## Status: REDESIGN_REQUIRED

- n_trials=4, fresh_episodes=6, eval_calls/procedure=24, candidates=8, all_seeds=True
- PDE-RPS fresh delta: -0.01809 CI [-0.03063,+0.00198] p=0.9455
- PDE vs G0 fresh delta: +0.01829 CI [+0.00806,+0.03094]
- RPS vs G0 fresh delta: +0.03638 CI [+0.02840,+0.04705]
- P(PDE beats baseline on fresh): 1.00
- P(RPS beats baseline on fresh): 1.00
- P(PDE beats RPS on fresh): 0.25
- False-positive rate (selected but loses to baseline on fresh): PDE 0.00, RPS 0.00
- Mean shrinkage (screen-fresh): PDE +0.02419, RPS +0.06111

## Interpretation
DEV ONLY. Not confirmatory. Small n (underpowered for MDE=0.02). No promotion.

## Actual dev result (completed)
- PDE-RPS fresh delta: -0.01809 CI [-0.03063278424403966, 0.0019798119828419378] p=0.9455
- PDE vs G0 fresh: +0.01829 CI [0.008064213199562534, 0.03093778050047738]; RPS vs G0 fresh: +0.03638 CI [0.028397238792240098, 0.047052798815843136]
- P(beat baseline fresh): PDE 1.00, RPS 1.00
- P(PDE beats RPS fresh): 0.25
- Mean shrinkage: PDE +0.02419, RPS +0.06111
- False positives: PDE 0.00, RPS 0.00

**Finding:** both procedures beat frozen baseline on fresh holdout in this small dev sample (4 trials), but RPS outperformed PDE on fresh delta (+0.036 vs +0.018 vs G0). PDE reduced shrinkage (0.024 vs 0.061) but was over-conservative and lost performance. Decision: **REDESIGN_REQUIRED** (calibration gain did not convert to superior validated improvement). No promotion.
