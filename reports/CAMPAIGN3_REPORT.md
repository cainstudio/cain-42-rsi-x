# Campaign 3 Report (Post-G10 Plateau Attack)

**AGI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED.**

## Changes (real, code-level)
- Cross-generation inheritance of adaptive-selector operator stats (decayed merge).
- Invention v2: AST numeric-constant mutation and statement-block crossover from elite program archive.
- Two-stage finalist selection: top-3 dev candidates re-ranked on holdout with full seeds before adoption.
- Same per-generation budgets as Campaign 2 (discovery=24, eval_budget=16).

## Sealed performance (original sealed suite, G0-G15)

| Gen | Mean | 95% CI |
|---|---:|---:|
| G0 | 0.4584 | [0.3730, 0.5266] |
| G1 | 0.5648 | [0.5228, 0.6038] |
| G2 | 0.5648 | [0.5255, 0.6038] |
| G3 | 0.5648 | [0.5255, 0.6034] |
| G4 | 0.5648 | [0.5255, 0.6038] |
| G5 | 0.5648 | [0.5255, 0.6034] |
| G6 | 0.5648 | [0.5255, 0.6038] |
| G7 | 0.5648 | [0.5255, 0.6038] |
| G8 | 0.5648 | [0.5255, 0.6038] |
| G9 | 0.5648 | [0.5255, 0.6038] |
| G10 | 0.5723 | [0.5484, 0.6026] |
| G11 | 0.5723 | [0.5473, 0.6026] |
| G12 | 0.5349 | [0.4789, 0.5908] |
| G13 | 0.5927 | [0.5398, 0.6366] |
| G14 | 0.5655 | [0.5384, 0.5964] |
| G15 | 0.5685 | [0.4736, 0.6497] |

G15-G10 delta: -0.0038 CI [-0.0874, 0.0670] p=0.5258
G15-G0 delta: +0.1101 CI [0.0009, 0.2359] p=0.0203
G10-G0 delta: +0.1139 CI [0.0316, 0.2304] p=0.0000

## Second-order (confirmatory)

- Selected policy: G12
- G0 mean yield: 0.1981
- Selected mean yield: 0.2218
- Delta: +0.0236 CI [-0.0001, 0.0474] p=0.0257
- Conclusion: **INCONCLUSIVE/NOT SUPPORTED in this run**

## Cross-domain transfer (SCHED/ROUTE)

| Gen | Mean |
|---|---:|
| G0 | 0.5877 |
| G1 | 0.8132 |
| G2 | 0.8132 |
| G3 | 0.8132 |
| G4 | 0.8132 |
| G5 | 0.8132 |
| G6 | 0.8132 |
| G7 | 0.8132 |
| G8 | 0.8132 |
| G9 | 0.8132 |
| G10 | 0.8467 |
| G11 | 0.8467 |
| G12 | 0.7860 |
| G13 | 0.8196 |
| G14 | 0.8220 |
| G15 | 0.8386 |

Delta G15-G10: -0.0080
Delta G15-G0: +0.2509

## Limits
- Synthetic tasks only; no external replication.
- Mutation/crossover operators are human-authored (machine applies them).
- Small seeds/budget; claims scoped to this harness.
