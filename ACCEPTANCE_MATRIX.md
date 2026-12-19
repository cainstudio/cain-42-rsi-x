# RSI-X Acceptance Matrix (honest status)

Status vocabulary (required): NOT IMPLEMENTED / IMPLEMENTED, NOT VALIDATED / PARTIAL / REPRODUCED / INDEPENDENTLY VERIFIED / ESTABLISHED WITHIN TESTED SCOPE.

## Outcome status

| Outcome | Status | Implementation evidence | Experiment/evaluation evidence | Limitation / blocker |
|---|---|---|---|---|
| 1. Genuinely smarter improver | IMPLEMENTED, NOT VALIDATED | `improver/candidate_generation/generator.py` (5 operators + adaptive weighting), `improver/adaptive_selection/selector.py`, `improver/invention_engine/invent.py`, `generations/G*/policy_after.json` | `experiments/second_order/g0_vs_g5_policy_yield.json` shows G5 policy yield delta +0.00978 but 95% CI [-0.0111,0.0322] (inconclusive); `results/ablations/frozen_policy_ablation.json` | Second-order gain not statistically supported; small scale; synthetic tasks |
| 2. Autonomous invention | PARTIAL | `improver/invention_engine/invent.py` (grammar synthesis, AST+ sandbox validation), `inventions/candidates/`, `inventions/validated/`, per-gen `invented/` | `inventions/INVENTION_PROVENANCE.json` (20 validated candidates, 1 adopted), `generations/*/candidates.json` selection logs | Grammar/templates/validator/evaluator are human-authored; invention is scoped to composition/params/selection, not open-ended novel algorithm discovery |
| 3. Self-improving architecture | IMPLEMENTED, NOT VALIDATED | `improver/self_modification/self_modify.py`, `run_rsix.py` meta-search/holdout acceptance | G2-G4 policy adopted (`generations/G*/lineage.json`, `policy_search.json`); independent G0-vs-G5 yield test inconclusive (`results/statistics/second_order.json`) | No confirmed second-order improvement on independent meta-test; policy changes small |
| 4. Generational inheritance G0-G5 | REPRODUCED (within this run) | `generations/G0..G5/` immutable snapshots, `lineage.json`, `config.json` | `experiments/inheritance/inheritance.json`, verifier lineage checks pass, `results/ablations/no_inheritance_ablation.json` | Single-environment reproduction only; not independently replicated |
| 5. Compounding self-improvement | PARTIAL | compounding measurement code in `run_rsix.py` | `experiments/compounding/compounding.json`, `results/statistics/generational_comparison.*`: G0->G1 +0.1064 then plateau G2-G5 (0 regressions but no further gains) | No sustained multi-generation compounding after G1; plateau unresolved |
| 6. Autonomous transfer | PARTIAL | transfer eval in `run_rsix.py` (unseen split + budget 24) | `experiments/transfer/transfer_results.json`: G0 0.4853, G5 0.7193, delta +0.2339, random 0.4999 | Same synthetic task family only; not cross-domain real-world transfer; leakage controls limited to split/budget change |
| 7. Public reproducible proof | PARTIAL (local) | full source/results/reports/verifier/tamper/checksums | `verification/offline_verifier.py` PASS (65 checks), `verification/tamper_tests/tamper_test.py` PASS, `verification/SHA256SUMS.txt` | Not pushed to GitHub in this run; no independent external replication; PS1 978e648 not found locally |

## Central question status
"Can RSI-X become progressively better at autonomously discovering, inventing, implementing, and validating improvements to its own improvement process, while preserving those discoveries across generations and transferring them to unfamiliar problems under controlled compute?"

**Answer (this run): NOT ESTABLISHED.** Evidence supports a scoped partial: G1 improved over G0 on sealed synthetic metric with validated invented mechanism and preserved lineage; transfer improved within synthetic family; but second-order improver improvement is inconclusive and compounding plateaus after G1.

## Not established
- AGI: NOT ESTABLISHED
- Full RSI: NOT ESTABLISHED
- Independent verification: NOT ESTABLISHED (0 external replications)
