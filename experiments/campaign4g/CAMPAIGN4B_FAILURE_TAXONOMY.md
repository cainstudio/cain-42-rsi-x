# Campaign 4B Failure Taxonomy (from frozen dev N=20)

Source: `experiments/campaign4b/dev_trials.json` (promoted 10, rejected 10: below-baseline 6, degradation 2, insufficient evidence 1, uncertain 1).

## Observed failure modes
- **BELOW_BASELINE**: selected/promoted candidate fails to beat frozen baseline on fresh holdout.
- **DEGRADATION**: screen/confirm signal degrades on fresh holdout (winner's curse).
- **INSUFFICIENT_EVIDENCE**: evaluation budget/noise too high for decision.
- **UNCERTAIN**: conflicting/unstable signals.
- **SELECTION_BIAS**: best-of-noisy-screen overestimates true quality (observed random gap +0.062 in local 4B dev sample).

## Working hypotheses (to test, not assumed)
- Equal-floor screening + conservative LCB may reduce winner's curse.
- Degradation penalty may reduce false promotion.
- Candidate diversity may reduce correlated failures.
- Transfer gate must be protected from tuning exposure.
