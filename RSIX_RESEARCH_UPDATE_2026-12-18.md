# RSI-X Research Update (2026-12-18 / published 2026-12-19 UTC)

**Repository:** https://github.com/cainstudio/cain-42-rsi-x  
**Branch:** `research/audit-and-c2plus` (research branch; `main` unchanged)  
**Published commit (this update):** see Section 13 for exact SHA after push verification.  
**Prior verified research commit:** `c2e9b15f45e039c68f8cd2fe01522b07a823a8d9`  
**Published main baseline commit:** `4d443f380f23ded0d206a48cffe9a691cac7385f`

## Scientific status (unchanged)

**AGI: NOT ESTABLISHED.**  
**RSI: EXPERIMENTAL.**  
**FULL RSI: NOT ESTABLISHED.**

This update publishes audit artifacts and small C3 calibration/pilot results. It does **not** establish second-order RSI, compounding RSI, autonomous invention beyond bounded human-authored search space, or AGI.

## 1. Research objectives

Audit the published G0–G10 RSI-X baseline, identify the highest-value bottleneck blocking evidence-backed second-order improvement, implement the smallest defensible instrumentation/fix, and run a preregistered small calibration/pilot to measure whether the selection/policy-improvement signal is real. Preserve negative/inconclusive results.

## 2. Architecture and component changes (research branch)

Scope: code changes are limited to policy evaluation/selection instrumentation and a bounded invention mutation operator; no frozen G0–G10 artifacts were modified.

- `improver/evaluation_engine/evaluator.py`: added configurable `inner_selection` mode (`dev` default, `holdout`, `two_stage`) with holdout-aware acceptance logging (`score_dev`, `score_hold`, `inner_selection`). Backward-compatible default preserves prior behavior.
- `improver/self_modification/self_modify.py`: policy knobs now include `inner_selection` and `holdout_margin` (bounded mutation).
- `improver/invention_engine/invent.py`: added bounded AST numeric-mutation over an existing validated archive (`_mutate_program`), exposed via `invent_mechanisms(..., archive=...)`; generator version marked `invention_engine.v2`. Provenance records `human_authored` (`grammar_templates`,`validator`,`evaluator`,`ast_mutation_operator`) and `machine_authored` (`template_or_archive_choice`,`parameter_sampling_or_ast_mutation`,`code_instantiation`,`selection`). **This is bounded machine-applied mutation over a human-authored operator/template space, not autonomous invention.**

## 3. Baseline experimental results (preserved, unchanged)

From sealed G0–G10 synthetic-harness evidence on `main` (small sample, 5 evaluation seeds [11,22,33,44,55]):

| Metric | Value |
|---|---:|
| G0 sealed mean | 0.4584 |
| G5 sealed mean | 0.5648 |
| G10 sealed mean | 0.5723 |
| G10-G5 delta | +0.00748 |
| G10-G0 delta | +0.1139 |
| Random-search control (no inheritance) | 0.4441 |
| Original second-order campaign (30 episodes) | delta +0.00525, 95% CI [-0.02055, 0.03087], p=0.332 (**INCONCLUSIVE / NOT SUPPORTED**) |
| Cross-domain transfer (SCHED/ROUTE) | G0 0.5815, G5 0.7530, G10 0.7396, random 0.5138 (synthetic; no post-G5 gain) |

Interpretation: solver improvement is partial; compounding is not established; second-order RSI is inconclusive.

## 4. Plateau diagnosis

Evidence (see `RSIX_BOTTLENECK_MAP.md`, `results/statistics/plateau_diagnosis.json`, campaign artifacts): G2/G3 produced dev-positive candidates that failed holdout (selection overfit/noise); only 4/240 candidates accepted total; post-G5 gains were small (+0.00748 G10-G5). `evaluate_policy` used dev-only inner selection, mirroring overfit risk. Second-order measurement was underpowered/noisy (CI crosses 0). Invention remained bounded to 6 human-authored grammar templates.

## 5. C3 selection calibration (pilot, underpowered)

Preregistration: `experiments/c3_selection_power/PREREGISTRATION.md`. Raw output: `experiments/c3_selection_power/calibration_c3a.json`. Runner: `experiments/c3_selection_power/run_c3.py`.

Design (calibration, small): 4 episodes per mode; modes `dev`, `two_stage`, `holdout`; dev/val per domain 2; val seeds 1; discovery budget 12; eval budget 12. Independent validation suite used disjoint salt.

| Mode | n | Realized validation gain mean | 95% CI | Reported dev improvement mean | False-accept rate | Mean accepted count |
|---|---:|---:|---:|---:|---:|---:|
| dev | 4 | +0.0070 | [-0.1135, 0.1275] | 0.2104 | 0.50 | 2.25 |
| two_stage | 4 | -0.0942 | [-0.2876, 0.0992] | 0.1196 | 0.50 | 0.75 |
| holdout | 4 | -0.1039 | [-0.2149, 0.0070] | 0.0891 | 0.75 | 2.25 |

**Result: INCONCLUSIVE / UNDERPOWERED CALIBRATION.** Reported dev improvements were larger than realized validation gains (overfit signal), but confidence intervals are wide and sample is too small to support a selection-rule claim.

## 6. C3 second-order pilot

Preregistration: `experiments/c3_selection_power/PREREGISTRATION.md`. Raw output: `experiments/c3_selection_power/pilot_c3b.json`.

Design (pilot, small): 8 episodes; 4 policy candidates screened (1 screen episode each); selected vs frozen G0 vs random-policy vs no-change; dev/val per domain 2; val seeds 1; discovery budget 12; eval budget 12.

| Comparison | Mean delta (yield) | 95% CI | p (normal approx) / note |
|---|---:|---:|---:|
| Selected vs frozen G0 | -0.0436 | [-0.1228, 0.0355] | p = 0.413 (normal approx) |
| Selected vs random policy | +0.0184 | [-0.0998, 0.1366] | CI crosses 0 |

Policy-yield means (pilot): frozen G0 0.2042 (CI [0.1211,0.2873]), selected 0.1606 (CI [0.0959,0.2253]), random 0.1422 (CI [0.0638,0.2205]), no-change 0.1005 (CI [0.0258,0.1752]).

**Result: NOT SUPPORTED / INCONCLUSIVE.** The pilot does not show second-order improvement. CIs cross zero; design is underpowered.

## 7. Statistical uncertainty

- C3a/C3b are small pilot/calibration runs (4–8 episodes, 1–2 validation seeds, tiny task suites). They are directionally useful for instrumentation only.
- Original second-order evidence remains inconclusive (CI crosses 0).
- No multiple-comparison correction is claimed; no confirmatory power target was met.
- No external replication exists.

## 8. Failed / unsupported hypotheses

- **Selected mutated policy improves over frozen G0 (C3b pilot): NOT SUPPORTED.** Delta -0.0436, 95% CI [-0.1228,0.0355], p=0.413.
- **Holdout/two-stage inner selection improves realized validation gain in C3a calibration: NOT SUPPORTED / INCONCLUSIVE.** Means were negative for two-stage/holdout in this tiny sample; CIs wide.
- **Prior claim (G0-G10): second-order RSI established: NOT SUPPORTED.**

## 9. Confirmed improvements (bounded)

- Audit artifacts identify and evidence-link the main bottleneck (selection noise/overfit + underpowered second-order measurement).
- `evaluate_policy` now supports holdout-aware/two-stage inner selection modes (instrumentation for future confirmatory tests). Default remains `dev`.
- Invention engine supports bounded AST mutation over validated archive with explicit provenance. This expands search locally but remains inside human-authored constraints.
- Preregistered C3 runner and raw outputs are published (including negative/inconclusive results).

## 10. Unresolved bottlenecks

- Underpowered second-order measurement (needs preregistered power-sized N).
- Selection generalization under equal compute not demonstrated.
- Invention bounded by 6 human-authored grammar templates + bounded AST mutation operator.
- No real-world/external benchmark transfer.
- No independent external replication.
- No sustained compounding evidence after G5.

## 11. Reproduction commands

Run from repo root on this branch:

```bash
# Verify published evidence (read-only)
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .

# Inspect C3 preregistration and raw outputs
cat experiments/c3_selection_power/PREREGISTRATION.md
cat experiments/c3_selection_power/DEVIATIONS.md
python3 -m json.tool experiments/c3_selection_power/calibration_c3a.json | head
python3 -m json.tool experiments/c3_selection_power/pilot_c3b.json | head

# Re-run small C3 pilot/calibration (writes only under experiments/c3_selection_power/)
python3 experiments/c3_selection_power/run_c3.py --mode c3a --episodes 4 --dev-per-domain 2 --val-per-domain 2 --val-seeds 1 --discovery-budget 12 --eval-budget 12 --out experiments/c3_selection_power/calibration_c3a_rerun.json
python3 experiments/c3_selection_power/run_c3.py --mode c3b --power-episodes 8 --screen-episodes 1 --policy-candidates 4 --dev-per-domain 2 --val-per-domain 2 --val-seeds 1 --discovery-budget 12 --eval-budget 12 --out experiments/c3_selection_power/pilot_c3b_rerun.json
```

Do **not** rerun `run_campaign2.py` for verification/publication; it mutates campaign artifacts.

## 12. Verification results

- `python3 verification/offline_verifier.py --root .` — PASS (65 checks, 0 errors) on local research package before publication of this update.
- `python3 verification/tamper_tests/tamper_test.py --root .` — PASS (baseline ok; summary tamper detected; lineage tamper detected; missing invention detected).
- `verification/SHA256SUMS.txt` refreshed to include modified/new research-branch files.

## 13. Exact Git / publication details

- Remote: `https://github.com/cainstudio/cain-42-rsi-x`
- Branch: `research/audit-and-c2plus`
- `main` unchanged at: `4d443f380f23ded0d206a48cffe9a691cac7385f`
- Prior research commit (already published): `c2e9b15f45e039c68f8cd2fe01522b07a823a8d9` (GitHub Actions verify-evidence success: https://github.com/cainstudio/cain-42-rsi-x/actions/runs/50417298233)
- This update commit: recorded in the final publication report / git log after push (must be verified by remote SHA).

## 14. Next confirmatory research requirements

1. **Power/confirmatory design (preregistered):** compute N from observed delta variance; set stopping rule and primary endpoint before run.
2. **Equal-compute controls:** frozen G0, selected policy, random-policy mutation, no-change, and additional-compute baseline under identical budgets.
3. **Disjoint evaluation:** separate dev/hold/confirmatory task salts and seeds; no calibration reuse.
4. **Selection rule test:** confirm whether two-stage/holdout inner selection reduces false accepts on a powered sample.
5. **Second-order claim gate:** only claim “better improver / second-order RSI supported” if preregistered confirmatory CI excludes 0 and controls pass.
6. **External replication package:** clean instructions + environment-free verifier run by an independent party.
7. **Invention boundary audit:** keep human-authored vs machine-authored provenance explicit; do not label bounded AST mutation as autonomous invention.

## Provenance / authorship boundary

- **Human-authored:** grammar templates, validators, evaluator, AST mutation operator, experiment harness, preregistration, analysis scripts, reports.
- **Machine-generated/applied (bounded):** template selection, parameter sampling, AST numeric mutation, candidate instantiation, policy/candidate selection within fixed harness.
- **Not established:** autonomous invention of new unbounded mechanisms, autonomous research agenda, independent replication, AGI/full RSI.
