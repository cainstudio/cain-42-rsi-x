# RSI-X research update, 18–19 December 2026

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · FULL RSI: NOT ESTABLISHED · Independent external replications: 0**

Two AI research sessions worked on this repository after the G0–G10 package was published on `main` (4d443f3, 00:08Z on 19 Dec). Their work is on two branches and kept apart:

| Branch | Who | What |
|---|---|---|
| `research/audit-and-c2plus` (this branch) | an opencode agent session (workspace `/tmp/opencode/rsix-audit`, commit `c2e9b15`) | audit docs at the repository root; C3 selection/power calibration and second-order pilot; harness code changes |
| `research/b731b1` | Claude session b731b1 (CAIN-42 LA node) | independent audit (`research/b731b1/RSIX_*.md`); re-execution of G0–G5; measurement of in-sample vs validated discovery yield; preregistered confirmatory study SO2 |

`main` is unchanged by both branches.

## 1. Research objectives
Find out whether RSI-X's improver gets better at finding and validating improvements to itself (second order), under equal compute, with controls and independent evaluation.

## 2. Architecture and component changes
- **On this branch (c2e9b15),** `improver/evaluation_engine/evaluator.py`, `improver/invention_engine/invent.py` and `improver/self_modification/self_modify.py` were changed:
  - new policy knobs `inner_selection` (dev | holdout | two_stage) and `holdout_margin`;
  - a held-out inner-selection path.

  **HUMAN-DESIGNED** (by the agent session), applied by hand. Historical generations G0–G10 still refer to the `main` code.
- **On `research/b731b1`:** no harness code is changed. New code is only in `research/b731b1/`.

## 3. Baseline results (from `main`; harness of unknown authorship; UNVERIFIED)
- Sealed quality on the original suite: G0 0.4584 → G1–G9 0.5648 → G10 0.5723 (5 seeds).
- On the campaign-2 suite: G6–G9 0.5808, G10 0.6640.
- Second order (campaign 2, 30 episodes, in-sample metric): +0.0052 [−0.0206, +0.0309], p = 0.332. **Inconclusive.**

## 4. Plateau diagnosis
After G1 the adopted mechanism never changes until G10. Policy adoptions at G2, G3, G4 and G9 leave the sealed score unchanged. Two explanations are supported by measurement (`research/b731b1/dev/`):
- **(a) The adoption metric is in-sample.** `evaluate_policy` returns best-dev minus incumbent-dev on the same data used for selection. Over 400 episodes: in-sample about 0.19, validated about 0.06, correlation 0.15–0.21.
- **(b) The tests are underpowered.** A 3-episode adoption test separates policies only about 60% of the time.

## 5. C3a selection calibration (this branch; PILOT / INCONCLUSIVE)
Realized validation gain of the accepted mechanism by inner-selection mode. n = 4 episodes per mode.

| Mode | Mean | 95% CI | False-accept rate |
|---|---|---|---|
| dev | +0.0070 | [−0.1135, +0.1275] | 0.50 |
| two_stage | −0.0942 | [−0.2876, +0.0992] | 0.50 |
| holdout | −0.1039 | [−0.2149, +0.0070] | 0.75 |

**Underpowered; no conclusion.** Raw: `experiments/c3_selection_power/calibration_c3a.json`.

## 6. C3b second-order pilot (this branch; NOT SUPPORTED / INCONCLUSIVE)
n = 8 episodes.

| Comparison | Metric | Mean | 95% CI | p |
|---|---|---|---|---|
| Selected policy vs frozen G0 | in-sample yield | −0.0436 | [−0.1228, +0.0355] | 0.413 |
| Selected policy vs random policy | in-sample yield | +0.0184 | [−0.0998, +0.1366] | |

**The same file also records validated gain, which points the other way:** selected 0.0934, frozen G0 0.0610, random 0.0260, no-change −0.0562. That is +0.032 for selected vs G0 at n = 8, also inconclusive. The in-sample metric and the validated metric disagree in sign; see §4. Raw: `experiments/c3_selection_power/pilot_c3b.json`.

## 7. Statistical uncertainty and provenance caveats for C3
- **The run's own record names commit 4d443f3,** but the C3 runs used the modified harness files that were only committed in c2e9b15. The recorded commit does not identify the code that ran. Exact code: c2e9b15.
- **`PREREGISTRATION.md` for C3 was committed together with the results** (results 00:18:53–00:19:01; commit 00:20:30). It documents intent, but it is not a preregistration in the sense of being fixed before results existed. `DEVIATIONS.md` records the small n.
- CI arrays in the C3 JSON are `[mean, low, high]`.

## 8. Failed or unsupported hypotheses
- **"The G0–G5 lineage is reproducible":** **FAILED.** Re-executing `run_rsix.py` from `experiments/baseline_snapshot/code` reproduces the mechanism lineage but not the policy lineage. It diverges at G3: the re-run G5 policy is `pol_91ff9b2a`, the published one `pol_3f247f3d`. The snapshot code differs from its own checksum manifest in 4 files (`research/b731b1/dev/reexec_G0_G5/`).
- **"Holdout / two-stage inner selection improves realized gain" (C3a):** not supported at n = 4.
- **"The selected policy beats frozen G0 on in-sample yield" (C3b, campaign 2):** not supported.

## 9. Confirmed improvements
**None confirmed.**

Development lead (b731b1; exploratory, metric chosen after looking): on validated yield at equal discovery budget over 400 episodes,
- G5 policy − G0: +0.0133 [+0.0016, +0.0250];
- G9 policy − G0: +0.0153 [+0.0034, +0.0272].

Confirmatory test SO2 was preregistered and pushed (`research/b731b1` @ 1d79e95, 00:21:50Z) before its seed round, drand 6740310 (00:32:00Z). Its result will be published on that branch whatever it shows.

## 10. Who did what
| Component | Classification |
|---|---|
| 6 invention templates, candidate operators, policy knobs, evaluator, all gates and tests, C3 and SO2 designs | **human-authored** (people or AI sessions) |
| Template instantiations with sampled parameters (`inv_*`) | **machine-generated candidates** |
| G1 `inv_e9aeaa4853`, G10 `inv_ebc9546d87` | **machine-selected mechanisms**, chosen by dev/holdout score |
| `propose_policy_mutation` knob changes | **machine-applied mutations** (bounded numeric) |
| Policy adoptions at G2, G3, G4, G9 | **second-order self-modification**, adopted on an in-sample metric |
| Independently replicated results | **none** |

Bounded numeric mutation of human-defined knobs is **not** autonomous invention.

## 11. Unresolved bottlenecks
Ranked in `research/b731b1/RSIX_BOTTLENECK_MAP.md`:
1. in-sample meta-objective;
2. underpowered adoption tests;
3. human-template ceiling;
4. single lineage;
5. narrow policy space;
6. transfer families share a generator;
7. unversioned historical code.

## 12. Reproduction
```
git clone https://github.com/cainstudio/cain-42-rsi-x.git && cd cain-42-rsi-x
git checkout research/audit-and-c2plus
python3 verification/offline_verifier.py            # 65 consistency checks (no re-execution)
python3 verification/tamper_tests/tamper_test.py    # 3 tamper cases
python3 experiments/c3_selection_power/run_c3.py --help
git checkout research/b731b1
python3 -I -B research/b731b1/so2/so2.py <BEACON_HEX> 2000 raw.json && python3 -I -B research/b731b1/so2/analyze_so2.py raw.json an.json
```
**Do not run `run_campaign2.py` in place: it rewrites campaign artifacts.**

## 13. Verification results (this branch at c2e9b15, session b731b1, 19 Dec)
- `offline_verifier.py`: ok, 65 checks, 0 errors.
- `tamper_test.py`: 3/3 detected.
- No file under `generations/`, `experiments/baseline_snapshot/`, `experiments/campaign2/`, `results/` or `reports/` differs from `main`.
- Secret scan: none found.
- These checks show internal consistency, not correctness.

The commit that adds this document is recorded in the publication report.

## 14. Next confirmatory requirements
1. **SO2 confirmatory** (preregistered, N = 2000, drand 6740310): validated yield of the G5 and G9 policies vs G0, with random-edit and 2× compute controls; Holm over the 2 primary tests.
2. **SO3:** lineages that select and adopt policies on validated yield with a sequential paired test, at equal total compute (extra evaluation charged), versus the original in-sample rule, a frozen G0 and a random-edit lineage. 16 independent lineages, G1–G6. Preregistered with a power analysis from SO2's variance.
3. **C3 at adequate N:** about 200+ episodes per mode for the SD seen. Preregister before running, and record the exact code commit.
4. **Beyond templates:** a typed program space with novelty measured separately from usefulness.
5. **Transfer:** a different task generator.
6. **External reproduction package** that does not take CAIN-42's conclusions as ground truth.

## 15. C4 confirmatory result (added after publication commit `13923fd`)

C4 was executed from the committed preregistration/runner revision `13923fd50e56ae054a5eb8db639a12066e0193e0` with preregistered defaults: 30 paired episodes per group; equal discovery/eval budget (24/16) for primary groups; 2x discovery budget extra-compute control; disjoint screen/confirmation salts.

**Primary (in-sample discovery yield):** selected - frozen G0 = +0.00138, bootstrap 95% CI [-0.05011,+0.05295], paired t p=0.9588 (two-sided normal approx), sign-flip permutation one-sided p=0.4734. Selected - random = +0.05249, 95% CI [+0.00633,+0.10104]. Selected - no_change = +0.02028, 95% CI [-0.02367,+0.06264].

**Secondary (independent confirmation validation gain):** selected 0.06553, frozen G0 0.08793, random -0.00836, no-change 0.04460, extra-compute 0.06738. The selected policy is worse than G0 on the independent validation metric despite a tiny positive in-sample primary delta.

**Decision: INCONCLUSIVE / NOT SUPPORTED.** The preregistered gate (CI excludes 0 and beats random/no-change) failed. No claim upgrade. Raw: `experiments/c4_second_order_confirmatory/results.json`, `summary.json`, `REPORT.md`.

## 16. SO2 validated-yield confirmatory study (added after data publication commit e8a12cd)

SO2 was preregistered and committed before data (`d25fa06`, record `e8a12cd`) and executed from `e8a12cdec57b3730598a11e636ebdbc69edb7ef9` with preregistered defaults: N=72 paired episodes/group, validated discovery yield primary endpoint on disjoint confirmation suite, equal-budget primary groups, random/no-change/2x-compute controls, and Holm correction over three co-primary comparisons.

| Comparison | Mean delta | Bootstrap 95% CI | Raw permutation p | Holm-adjusted p |
|---|---:|---:|---:|---:|
| selected - frozen G0 | +0.01404 | [-0.01764, +0.04465] | 0.3902 | 0.3902 |
| selected - random | +0.02434 | [-0.00164, +0.05200] | 0.0904 | 0.2712 |
| selected - no-change | +0.01905 | [-0.00529, +0.04389] | 0.1377 | 0.2754 |

Group validated-yield means: frozen G0 0.06345, selected 0.07750, random 0.05315, no-change 0.05845, extra-compute 0.04139. In-sample yield means were larger (selected 0.21025 vs frozen G0 0.19592), again showing the in-sample objective overstates improvement. Equal-budget accounting: primary groups 5,328 mean total oracle calls each; extra-compute 8,784 (2x discovery, same validation cost).

**Decision: INCONCLUSIVE / NOT SUPPORTED.** All point estimates were positive, but all CIs include 0 and all Holm-adjusted p-values exceed 0.05. No claim upgrade. Raw: `experiments/so2_validated_confirmatory/results.json`; summary; report; external-reproduction verifier PASS (0 errors).
