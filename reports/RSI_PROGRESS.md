# RSI Progress Report

**AGI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED.**

Scope: stdlib-only synthetic harness measuring mechanism-discovery improvement across G0-G5.

## Generational sealed performance (same suite, same seeds)

| Generation | Mean quality | 95% CI |
|---|---:|---:|
| G0 | 0.4584 | [0.3672, 0.5280] |
| G1 | 0.5648 | [0.5228, 0.6038] |
| G2 | 0.5648 | [0.5255, 0.6038] |
| G3 | 0.5648 | [0.5255, 0.6038] |
| G4 | 0.5648 | [0.5228, 0.6038] |
| G5 | 0.5648 | [0.5255, 0.6038] |

**G5 vs G0 delta:** +0.1064 (95% CI [0.0296, 0.1833], one-sided bootstrap p=0.0000)

## Second-order (improver policy yield, equal discovery budget)

- G0 policy mean yield: 0.2074
- G5 policy mean yield: 0.2172
- Delta: +0.0098 (95% CI [-0.0309, 0.0500])
- Conclusion: INCONCLUSIVE/NOT SUPPORTED in this run

## Transfer (unseen split, budget=24)

- G0 transfer: 0.4853
- G5 transfer: 0.7192
- Delta: +0.2339

## Inventions

- Total invented (validated by AST+sandbox): 11
- Adopted as generation mechanism: 1

## Controls / ablations

- Random search (same per-gen budget, no inheritance): mean 0.4441
- Frozen-policy ablation: [{"generation": "G1", "sealed_mean_quality": 0.5745092734775402}, {"generation": "G2", "sealed_mean_quality": 0.5447520610105243}, {"generation": "G3", "sealed_mean_quality": 0.5447520610105243}, {"generation": "G4", "sealed_mean_quality": 0.5447520610105243}, {"generation": "G5", "sealed_mean_quality": 0.5447520610105243}]
- No-inheritance ablation: [{"generation": "G1", "sealed_mean_quality": 0.5911788568631964}, {"generation": "G2", "sealed_mean_quality": 0.5085393360315035}, {"generation": "G3", "sealed_mean_quality": 0.579242683665317}, {"generation": "G4", "sealed_mean_quality": 0.5853316361704219}, {"generation": "G5", "sealed_mean_quality": 0.5426753355734791}]

## Regressions

- Step regressions: 0 []

## Limitations

- Synthetic constructed tasks only; not real-world problem solving.
- Grammar/evaluator/acceptance rule are human-authored; invention is scoped to grammar composition.
- Small scale (5 seeds). No external independent replication was performed.
- This supports a scoped claim of measured recursive improvement in this harness, not AGI or full open-ended RSI.
