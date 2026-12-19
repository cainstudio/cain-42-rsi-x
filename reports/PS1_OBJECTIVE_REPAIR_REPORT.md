# PS1 Objective-Repair (Exploratory) Report

**AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL.**

## Question
Does a stricter two-stage judge (dev screen + holdout recheck) reduce false acceptance vs the original single-dev judge, and at what compute/power cost?

## Setup (actual run)
- Artifact: `experiments/ps1_objective_repair/ps1_results.json`
- Salt: `RSIX-PS1-OBJREPAIR-2026-12-18`
- 20 episodes x 20 candidates = 400 candidate-judge decisions per judge.
- Candidates: fresh grammar-invented + generated param candidates per episode.
- Judges: `original` (dev only), `two_stage` (dev then holdout), `random` (0.25 accept, no eval), `no_change`.
- Independent validation: separate val suite (5 tasks/domain) and seeds [101,102,103], never used by judges.
- Cost units: mechanism-evaluation calls proxy (suite * seeds * evaluations).

## Results (from artifact)

| Judge | Accept rate | False accept among accepted | False reject among true-good | Mean true gain (accepted) | Total cost units | Cost/accept |
|---|---:|---:|---:|---:|---:|---:|
| original | 0.485 | 0.510 | 0.518 | 0.0113 | 14400 | 74.2 |
| two_stage | 0.255 | 0.461 | 0.721 | 0.0224 | 21384 | 209.6 |
| random | 0.220 | 0.477 | 0.766 | 0.0003 | 0 | 0.0 |
| no_change | 0.000 | n/a | 1.000 | 0.0000 | 0 | n/a |

## Interpretation (honest)
- Two-stage reduced false-accept rate among accepted (0.461 vs 0.510) and increased mean true gain of accepted candidates (0.0224 vs 0.0113).
- But it also sharply reduced power (false reject 0.721 vs 0.518), accepted fewer candidates, and cost ~1.49x total / ~2.83x per accept.
- This is a **gate quality / power-cost tradeoff** signal, not proof of a better improver and not second-order RSI.
- The original PS1 commit `978e648` mentioned in the mandate was **not found** in local `/root/cain-repo.git`; this experiment is a fresh local objective-repair test, not a reproduction of that commit.

## Status
IMPLEMENTED, NOT VALIDATED (exploratory; single run configuration; needs preregistered confirmatory with power analysis and downstream solver-improvement measurement).
