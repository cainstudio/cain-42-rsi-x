# Campaign 4C Failure Analysis

## Observed
- Failure-conditioned v1 encoded coarse lessons (equal floor + LCB + degradation gate) but did not outperform random on fresh holdout (N=5 dev).
- Random remained competitive on holdout in this run, indicating candidate-space/selection signal remains weak.
- Winner's curse gaps remain material for some methods.

## Root-cause hypotheses (not established)
1. Candidate space too small / mutations superficial (parameter tweaks only).
2. History signal too coarse (no per-policy vector features; only aggregate outcomes).
3. Evaluation noise dominates at N=5 and 2-episode screens.
4. Selection objective misaligned with holdout survival.

## Falsifiable next tests
- Add per-policy feature logging and train simple holdout-survival predictor on history; test vs random.
- Increase trial count to power-sized dev subset with fixed prereg.
- Use untouched transfer-family holdout as selection gate.
