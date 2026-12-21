# Stage 11 preregistered experiment: results

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E / BOUNDED RSI: NOT ESTABLISHED · External replication: NOT REPLICATED**

- Frozen code and preregistration: commit `8638daf02b` (pushed before the run). Prereg SHA-256 `50e96948c4d66284…`. Tree clean at start: True.
- Run: 2026-12-21T14:47:30Z to 2026-12-21T15:03:13Z on 6 CPUs (phase 1 667.1 s, phase 2 26.1 s).
- Independent verifier (`verifier/verify11.py`, its own interpreter and oracle): **PASS** (11 checks).

## Preregistered hypotheses

| Hypothesis | Mean difference | One-sided 95% lower bound | p | Holm threshold | Verdict |
|---|---|---|---|---|---|
| H1_S11_vs_best_fixed | +0.0368 | +0.0262 | 0.0000 | 0.0100 | **SUPPORTED** |
| H2_S11_vs_LEGACY | +0.0038 | -0.0076 | 0.2767 | 0.0500 | **NOT SUPPORTED** |
| H3_S11_vs_RAND | +0.0216 | +0.0074 | 0.0063 | 0.0125 | **SUPPORTED** |
| H4_S11_vs_NOLIB | +0.0088 | -0.0031 | 0.1157 | 0.0250 | **NOT SUPPORTED** |
| H5_S11_vs_NOTARGET | +0.0139 | -0.0034 | 0.0933 | 0.0167 | **NOT SUPPORTED** |
| H6 gate validity | stat-gate false retains 28/200 (upper 95% 0.187); power 1.00 on 50 | | | | **NOT SUPPORTED** |
| H8 continuity | SIGKILL rc -9, alive when killed: True; new PID True; checkpoints identical True; final hash identical True; tamper refused True | | | | **SUPPORTED** |

Best fixed baseline on T_orig (chosen on the test, which is conservative): `dsl_greedy` = 0.6205.

Rules compared on the 200 preregistered null pairs. **Post-hoc correction:** these pairs were NOT equal in true quality; the twin is better. See Post-hoc analyses:

- statistical gate: 0.140 false retains;
- naive "validation mean higher" rule: 0.440;
- the legacy RSI-X rule on the legacy evaluator (same mechanism, two ids): adopted 0.545.

## Exploratory (H7): different budget and untouched domains

- T_budget: S11 minus best fixed (`dsl_thompson`) = +0.0247, lower bound +0.0030
- T_transfer: S11 minus best fixed (`dsl_thompson`) = +0.0315, lower bound +0.0177

## Per arm (untouched test T_orig; 8 independent lineages each)

| Arm | Mean | Per-lineage test score | Retained per lineage | Retains not better on test |
|---|---|---|---|---|
| LEGACY | 0.6535 | 0.648, 0.658, 0.641, 0.671, 0.644, 0.656, 0.655, 0.654 | [2, 5, 5, 4, 2, 3, 3, 1] | - |
| NOGATE | 0.6570 | 0.621, 0.687, 0.652, 0.649, 0.654, 0.652, 0.676, 0.666 | [2, 5, 1, 6, 4, 2, 3, 3] | 8/26 |
| NOLIB | 0.6485 | 0.621, 0.653, 0.654, 0.652, 0.652, 0.652, 0.652, 0.652 | [0, 1, 1, 2, 1, 1, 1, 1] | 0/8 |
| NOTARGET | 0.6434 | 0.664, 0.645, 0.653, 0.621, 0.617, 0.621, 0.639, 0.688 | [2, 1, 2, 0, 1, 0, 1, 1] | 1/8 |
| RAND | 0.6357 | 0.621, 0.652, 0.654, 0.648, 0.621, 0.621, 0.652, 0.618 | [0, 1, 1, 1, 0, 0, 1, 1] | 1/5 |
| S11 | 0.6573 | 0.652, 0.656, 0.676, 0.672, 0.677, 0.652, 0.652, 0.621 | [1, 1, 2, 1, 1, 1, 1, 0] | 0/8 |

Fixed baselines (T_orig / T_budget / T_transfer):

- `dsl_greedy`: 0.6205 / 0.7215 / 0.7154
- `dsl_thompson`: 0.6127 / 0.7757 / 0.7301
- `dsl_ucb1`: 0.4621 / 0.6794 / 0.6081
- `legacy_baseline_eps0.3`: 0.4816 / 0.6370 / 0.5965
- `legacy_thompson`: 0.4816 / 0.6842 / 0.5729
- `legacy_ucb`: 0.4816 / 0.6794 / 0.6025

## Inheritance, invention and hypotheses (S11)

- Library size at the end, per lineage: [4, 3, 5, 9, 4, 6, 6, 5]. Final incumbent uses a machine-invented primitive: [False, False, True, False, True, False, False, False].
- Hypothesis confirmed (candidates built under the hypothesis beat the others on the weak domain): 0.34375.
- Test-score trajectory of the incumbent after each generation (evaluated only after all decisions were final):
  - rep0: 0.621 → 0.652 → 0.652 → 0.652 → 0.652 → 0.652 → 0.652 → 0.652
  - rep1: 0.621 → 0.621 → 0.621 → 0.621 → 0.621 → 0.656 → 0.656 → 0.656
  - rep2: 0.651 → 0.651 → 0.651 → 0.651 → 0.676 → 0.676 → 0.676 → 0.676
  - rep3: 0.621 → 0.621 → 0.621 → 0.621 → 0.621 → 0.672 → 0.672 → 0.672
  - rep4: 0.621 → 0.621 → 0.621 → 0.677 → 0.677 → 0.677 → 0.677 → 0.677
  - rep5: 0.621 → 0.621 → 0.621 → 0.652 → 0.652 → 0.652 → 0.652 → 0.652
  - rep6: 0.621 → 0.652 → 0.652 → 0.652 → 0.652 → 0.652 → 0.652 → 0.652
  - rep7: 0.621 → 0.621 → 0.621 → 0.621 → 0.621 → 0.621 → 0.621 → 0.621
- Final S11 programs:
  - rep0: `S = add(sqrt(sd), m)`, `F = m`
  - rep1: `S = mul(mul(m, u), mul(m, m))`, `F = m`
  - rep2: `S = add(mul(ts, m), add(sqrt(m), ifpos(L2_0, t, L2_1)))`, `F = m`, library used: {'L2_0': 'max(0.0517, u)', 'L2_1': 'mul(m, max(0.0517, u))'}
  - rep3: `S = add(m, add(m, sub(0.1851, inv(ts))))`, `F = m`
  - rep4: `S = L1_0`, `F = mul(m, 1.0)`, library used: {'L1_0': 'mul(sqrt(ts), m)'}
  - rep5: `S = add(m, sd)`, `F = mul(m, 0.2312)`
  - rep6: `S = add(m, min(sd, t))`, `F = m`
  - rep7: `S = m`, `F = m`

Equal compute (candidate evaluations, dev runs and validation runs identical across all arms and lineages): **True**.

## Verifier checks

- PASS: prereg file exists in the run's commit (8638daf02b226e6ca60804c8e6cde01cd8278e4b)
- PASS: prereg hash recorded by run == committed prereg
- PASS: run tree was clean (frozen code) (git_dirty=False)
- PASS: run commit is an ancestor of repository HEAD
- PASS: all DSL lineage hash chains valid (40 chains)
- PASS: untouched test salt absent from all lineage artifacts
- PASS: independent re-scoring of DSL finals + DSL baselines matches exactly (43 programs, 0 mismatches; legacy mechanisms not re-scored)
- PASS: per-replicate arm means recomputed from raw scores
- PASS: H1-H5 mean differences recomputed
- PASS: H6 counts recomputed
- PASS: equal compute across all arms and replicates (candidate evals, dev runs, val runs) ([[384, 47040, 2880]])

## Post-hoc analyses (NOT preregistered; reported because they change how H6 should be read)

1. **The preregistered H6 null was not a null.** Lowest-index tie-breaking makes greedy re-pull arms it has already tried. Greedy scans arms from index 0 upward, so tried arms always have lower indices than untried ones. Random tie-breaking explores more: 8.0 vs 6.6 distinct arms, and +0.007 normalized quality on 1,800 runs. In the preregistered pairs, the twin was retained 27/100 times as candidate (mean +0.022) and greedy 1/100 (mean -0.029). So the gate mostly detected a real difference, and H6 does not measure its false-retain rate. The H6 verdict stays NOT SUPPORTED as preregistered.
2. **Valid null** (the same program on the same tasks with arm labels permuted; equal expected quality by exchangeability), `greedy`: the preregistered run-level gate retained 16/200 (0.080); a task-clustered bootstrap retained 7/200 (0.035); nominal 0.05.
2. **Valid null** (the same program on the same tasks with arm labels permuted; equal expected quality by exchangeability), `S11_rep2_final`: the preregistered run-level gate retained 9/200 (0.045); a task-clustered bootstrap retained 7/200 (0.035); nominal 0.05.
   Reading: the run-level gate is near nominal but slightly too permissive in one case. Resampling by task (clustered) is at nominal. Stage 12 should switch to the clustered gate.

## Closure analysis (descriptive)

- S11 retained 8 improvements across 8 lineages x 8 generations. **All of them were better on the untouched test** (0 were not).
- Lineages with two or more consecutive retained improvements: **1/8**. The typical lineage makes one improvement, then plateaus.
- The one multi-step lineage (rep2) improved at G0 (weak domain MATH), then again at G4, after its profile had moved to a different weak domain (REPAIR). It used two primitives that the system invented and inherited (L2_0, L2_1). That is one instance of the discover -> improve -> inherit -> discover-a-new-weakness -> improve-again pattern. It is not a repeatable result.
- Hypothesis targeting did not help: hypotheses were confirmed in 0.34375 of generations, and H5 is not supported.
- Library learning: not shown to help (H4 not supported). It was used by 2 of the 8 final S11 programs.
- LEGACY, re-scored fairly, is close to S11 (H2 not supported). The legacy template programs are good mechanisms; the legacy failure was measurement, not search.

## What this does and does not show

- Only first-order mechanism search (with inheritance) is tested here. **Second-order improvement was not tested.**
- The tasks are constructed synthetic best-arm problems; the DSL, mutation operators and evaluator are human-authored.
- Every check was run by the project on one host. It is not independent replication.
