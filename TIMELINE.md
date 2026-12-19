# Timeline (G0–G10)

All generations are local synthetic-harness experiments. Generation number ≠ proof of compounding.

| Gen | What happened | Proposed/selected by | Accepted? | Measured sealed quality (original suite) | Inherited by next | Notes |
|---:|---|---|---|---:|---|---|
| G0 | Frozen baseline mechanism/policy (`epsilon_greedy`, policy_g0) | human-authored baseline | baseline | 0.4584 | G1 | Baseline snapshot. |
| G1 | First meaningful improvement; invented mechanism adopted | machine-generated candidate (grammar invention) + selection rule | mechanism adopted | 0.5648 (+0.1064 vs G0) | G2 | Holdout improved; sealed improved. |
| G2 | Dev candidates existed but failed holdout validation | machine-generated candidates | no mechanism adoption; policy adopted (self-mod) | 0.5648 | G3 | Plateau diagnosis: dev overfit / holdout rejection. |
| G3 | Candidates failed holdout | machine-generated candidates | no mechanism adoption; policy adopted | 0.5648 | G4 | No sealed gain. |
| G4 | No dev-accepted candidates | machine-generated candidates | no | 0.5648 | G5 | Plateau continues. |
| G5 | No dev-accepted candidates | machine-generated candidates | no | 0.5648 | G6 | End of baseline campaign. |
| G6 | Post-G5 campaign (expanded grammar/operator) | machine-generated candidates | no | 0.5648 (campaign2 eval context) | G7 | No adoption. |
| G7 | No adoption | machine-generated candidates | no | 0.5648 | G8 | Selected in 2nd-order selection phase but confirmatory inconclusive. |
| G8 | No adoption | machine-generated candidates | no | 0.5648 | G9 | No sealed gain. |
| G9 | Policy adoption | machine self-mod policy mutation | policy adopted | 0.5648 | G10 | No mechanism gain. |
| G10 | Mechanism adoption (invented program) | machine-generated invention candidate | mechanism adopted | 0.5723 (+0.00748 vs G5) | — | Small post-G5 gain; not sustained compounding. |

## Per-generation evidence
- Config/mechanism/policy/lineage/candidates/evaluation: `generations/G*/`
- Plateau diagnosis: `reports/PLATEAU_DIAGNOSIS.md`
- Compounding: `experiments/campaign2/compounding_g0_g10.json`
