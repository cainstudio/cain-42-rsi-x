# Campaign 4B Development Study (NOT CONFIRMATORY)

**Status: DEVELOPMENT/CALIBRATION ONLY. Underpowered for confirmatory. No promotion.**

N=6 paired trials (underpowered; ~70-76 needed for mde=0.02 at sd~0.068, see CAMPAIGN4B_POWER_REPORT.json).
Budget per method per trial: 18 episode-evals. use_all_seeds=True. Seeds=[7, 8].

## Per-method (holdout)

| Method | hold mean | delta vs baseline (mean) | 95% CI | win rate vs baseline | mean winner's curse gap |
|---|---:|---:|---:|---:|---:|
| random | 0.1960 | +0.0127 | [-0.0241,+0.0526] | 0.50 | +0.0618 |
| guided_c4 | 0.1961 | +0.0128 | [-0.0129,+0.0385] | 0.50 | -0.0156 |
| conservative_lcb | 0.2324 | +0.0491 | [+0.0161,+0.0821] | 0.83 | +0.0251 |
| reliability_first | 0.2096 | +0.0263 | [+0.0135,+0.0369] | 1.00 | -0.0105 |

## Pairwise vs random (holdout)

- guided_c4_minus_random: mean=+0.00011 CI=[-0.03182,+0.02957] p=0.4682 win_rate=0.67
- conservative_lcb_minus_random: mean=+0.03640 CI=[+0.01412,+0.06182] p=0.0000 win_rate=0.83
- reliability_first_minus_random: mean=+0.01361 CI=[-0.02804,+0.05476] p=0.2677 win_rate=0.67
- reliability_first_minus_guided: mean=+0.01350 CI=[-0.00753,+0.03619] p=0.1148 win_rate=0.50

## Honest interpretation

- Development only; not confirmatory; underpowered. No promotion.
- Any method beating random but not baseline is NOT a validated improver.
- Winner's curse gap = screen_mean - hold_mean (positive means overestimation).


## Instrumented dev pilot (real, DEV ONLY)
- Script: `experiments/campaign4b/run_campaign4b_dev_pilot_instrumented.py` (v2 evidence-driven mutation wired; halving+LCB+diversity; matched RPS).
- 5 trials x 10 confirmatory episodes, budget 24 eval-calls, 8 candidates, use_all_seeds=True.
- Aggregate PDE-RPS delta: +0.00679, 95% CI [-0.01374, +0.03150], p_one_sided=0.2587, win_rate=0.4. **REDESIGN (no reliable advantage).**
- Winner's-curse shrinkage (selection mean - confirm mean): PDE +0.02831 vs RPS +0.07348. PDE selection was **better calibrated/less over-optimistic** (diagnostic signal), but this did NOT translate into a confirmed procedure-level performance win.
- vs G0: PDE +0.02653, RPS +0.01974 (both small positive, underpowered).

## Updated answers
1. Predicts fresh eval better? PARTIAL diagnostic signal (lower shrinkage) but not confirmed as reliable predictor.
2. Reduces winner's curse? DIAGNOSTIC SIGNAL YES on this small dev sample (0.028 vs 0.074 shrinkage); NOT confirmatory.
3. Reduces false-positive promotion? NOT TESTED (no promotion gate run).
4. Outperforms complete random discovery procedure? NO (CI crosses 0, win rate 0.4).
5. Beats frozen baseline? NO demonstrated.
6. Transfers across independent task domains? NOT TESTED.
7. Survives independent seeds? NOT TESTED.
8. Sufficiently powered? NO.
9. Confirmatory prereg ready to freeze? NO.
10. Next evidence: powered dev with per-candidate traces + calibrated holdout gate; only then consider confirmatory.
