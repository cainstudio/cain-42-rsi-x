# Campaign 4B Research Plan (Development)

## Question
Can a reliability-first policy-discovery procedure reduce winner's curse / false-positive selection and produce candidates that beat the frozen G0 baseline on fresh holdout evaluation, under matched compute?

## Context (audited)
- Campaign 3: selected G9 +0.021264 vs G0, CI [-0.009066,+0.050186], p=0.08525, N=20; inside random-policy range. INCONCLUSIVE.
- Campaign 4 (local dev pilot): guided vs random holdout delta -0.01406 (CI [-0.04360,0.01181], p=0.849) — guided worse than random under matched budget. NO_CREDIBLE_ADVANTAGE_REDESIGN.
- User-reported C4 dev reference (preserved as reported): guided>random (+0.0474, p=0.00675, N=6) but neither beat frozen baseline (0.1822). Interpretation preserved: not evidence of better improver.

## Hypothesis (dev)
Reliability-first selection (equal evidence floor + conservative LCB + degradation penalty + explicit INSUFFICIENT_EVIDENCE gate) will reduce screen-to-holdout gap (winner's curse) and false-positive promotions vs C4 guided selection, under matched budget.

## Primary dev endpoint
Mean winner's curse gap (screen_mean - holdout_mean) per procedure; and delta vs frozen baseline on fresh holdout.

## Comparators (matched budget)
A. Frozen baseline (G0) reference.
B. Random search (uniform, same space). 
C. C4 guided (successive halving + knob credit + diversity).
D. Conservative LCB (equal screen, LCB ranking).
E. Reliability-first C4B (equal floor + LCB + confirm split + degradation penalty + gate).

## Design
- Paired independent trials; same salts/seeds/budgets.
- Development/calibration only. Confirmatory blocked until power-sized prereg frozen.
- Power reference: ~70-76 paired trials for mde=0.02 at sd~0.067 alpha=0.05 one-sided power=0.8 (see CAMPAIGN4B_POWER_REPORT.json). Dev run is underpowered.
