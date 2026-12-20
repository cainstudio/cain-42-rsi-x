# Plateau Diagnosis (G1-G5)

Original baseline run (frozen in `experiments/baseline_snapshot/`).

| Gen | Dev best | Holdout best | Holdout parent | Holdout delta | Adopted | Accepted (dev) |
|---:|---:|---:|---:|---:|:---:|---:|
| G1 | 0.6310 | 0.5600 | 0.4219 | +0.1381 | True | 1 |
| G2 | 0.6584 | 0.5825 | 0.6092 | -0.0267 | False | 1 |
| G3 | 0.6537 | 0.5938 | 0.6699 | -0.0761 | False | 1 |
| G4 | 0.6375 | 0.6778 | 0.6778 | +0.0000 | False | 0 |
| G5 | 0.6477 | 0.6294 | 0.6294 | +0.0000 | False | 0 |

## Findings
- G1 discovered an invented mechanism that improved dev and also generalized to holdout (+0.1381) and sealed (+0.1064 vs G0). Adopted.
- G2/G3 found candidates with dev gains (accepted by dev margin) but they **failed holdout validation** (negative holdout delta vs parent). This indicates dev-overfitting / noisy selection, not lack of candidate novelty.
- G4/G5 produced no dev-accepted candidates; best candidates did not beat incumbent on dev.
- Sealed plateau after G1 is explained by: (a) only G1 mechanism adopted; (b) later candidates overfit dev or failed to improve; (c) discovery budget/operator mix may be insufficient; (d) holdout gate correctly rejected non-generalizing candidates.
- This is a selection/generalization bottleneck, not evidence that no better mechanisms exist in the search space.

## Next interventions (tested in campaign 2)
- Expand invention grammar (more structural templates) and add composition operator.
- Use stronger holdout-aware selection (evaluate top dev candidates on holdout before adoption; already present) and increase discovery budget.
- Run stronger second-order meta-experiment with more episodes/seeds (preregistered).
- Add genuinely different transfer domain and evaluate G6+ lineage.
