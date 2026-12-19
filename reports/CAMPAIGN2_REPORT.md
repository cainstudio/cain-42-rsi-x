# Campaign 2 Report (Post-G5)

**AGI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED.**

## What changed vs baseline
- Expanded invention grammar from 4 to 6 templates (added `ucb_tuned`, `greedy_then_ucb`).
- Added `compose_hybrid` candidate-generation operator (structural composition).
- Added cross-domain transfer families SCHED/ROUTE (different structure/noise/n).
- Ran G6-G10 with same per-generation budget and self-mod active.
- Ran stronger second-order confirmatory test (30 meta-episodes, preregistered decision rule).
- Baseline G0-G5 preserved in `experiments/baseline_snapshot/`.

## G0-G10 sealed performance (original sealed suite)

| Gen | Mean | 95% CI |
|---|---:|---:|
| G0 | 0.4584 | [0.3730, 0.5266] |
| G1 | 0.5648 | [0.5259, 0.6038] |
| G2 | 0.5648 | [0.5259, 0.6068] |
| G3 | 0.5648 | [0.5255, 0.6034] |
| G4 | 0.5648 | [0.5255, 0.6038] |
| G5 | 0.5648 | [0.5228, 0.6038] |
| G6 | 0.5648 | [0.5259, 0.6038] |
| G7 | 0.5648 | [0.5228, 0.6038] |
| G8 | 0.5648 | [0.5259, 0.6038] |
| G9 | 0.5648 | [0.5255, 0.6038] |
| G10 | 0.5723 | [0.5470, 0.6000] |

G10-G0 delta: +0.1139. G10-G5 delta: +0.0075. Regressions: 0.

## Stronger second-order (30 confirmatory meta-episodes)

- Selected policy: G7 (selection scores: {'G0': 0.26325488975335604, 'G5': 0.20131336388147886, 'G6': 0.27725707976586794, 'G7': 0.30242462300865486, 'G8': 0.1996092673413525, 'G9': 0.2881114811612987, 'G10': 0.16268350904608583})
- G0 mean yield: 0.1882
- Selected mean yield: 0.1934
- Delta: +0.0052 (95% CI [-0.0206, 0.0309], one-sided p=0.3320)
- Conclusion: **INCONCLUSIVE/NOT SUPPORTED in this run**

## Cross-domain transfer (SCHED/ROUTE, different families)

| Gen | Mean |
|---|---:|
| G0 | 0.5815 |
| G1 | 0.7530 |
| G2 | 0.7530 |
| G3 | 0.7530 |
| G4 | 0.7530 |
| G5 | 0.7530 |
| G6 | 0.7530 |
| G7 | 0.7530 |
| G8 | 0.7530 |
| G9 | 0.7530 |
| G10 | 0.7396 |

Random control: 0.5138. G10-G0 delta: +0.1581. G10-G5 delta: -0.0134.

## Honesty/limits

- Still synthetic tasks (no real-world benchmark). Grammar remains human-authored (expanded, not removed).
- No external replication. No GitHub publication verified by this run.
- Second-order result must be read by CI, not point estimate.
- Plateau indicates local optimum / search-space limit under current budget; not solved by this campaign unless metrics show it.
