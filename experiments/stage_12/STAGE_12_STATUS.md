# Stage 12: Breaking the Generational Plateau & Testing Repeatable Second-Order RSI — Status & Scientific Summary

**AGI: NOT ESTABLISHED · FULL RSI CLOSURE: NOT ESTABLISHED · REPEATABLE SECOND-ORDER RSI: NOT YET ESTABLISHED (MIXED / PARTIAL EVIDENCE) · External replication: NOT REPLICATED**

## 1. Stage 11 Audit, Reproduction & Plateau Diagnostics (Exploratory, Preserved)

1. **Clean-clone Stage 11 reproduction (`fb75a2d` / frozen `8638daf`):**
   - Independent verifier `verify11.py` PASSED `11/11` checks; `411/411` SHA-256 manifest entries verified.
   - Full re-execution from frozen commit `8638daf` reproduced all `368/368` lineage checkpoints byte-identically (`evidence/repro_stage11/REPRODUCTION.md`, `VERIFY11_repro.json`).
2. **Causal test of Stage 11 `rep2` G4 inherited primitives (`L2_0`, `L2_1`) — REFUTED AS DEAD CODE (INTRON):**
   - `rep2` G4's program `add(mul(ts, m), add(sqrt(m), ifpos(L2_0, t, L2_1)))` with `L2_0 = max(0.0517, u)` and `L2_1 = mul(m, max(0.0517, u))` always evaluates `L2_0 > 0`, returning arm-invariant `t`, which cancels out in `argmax`.
   - Stripping `ifpos(L2_0, t, L2_1)` to `add(mul(ts, m), sqrt(m))` yields **`0.000000000000` maximum absolute score difference across 720 runs** (`0/720` nonzero diffs).
   - `L2_0` and `L2_1` were semantically dead introns; Stage 11 `rep2` G4 did **not** demonstrate functional primitive inheritance.
3. **Why 7 of 8 Stage 11 lineages plateaued (`evidence/diagnostics/STAGE11_AUDIT_DIAG.json`, `diagnostics/DIAGNOSTICS.md`):**
   - **Underpowered validation gate:** 60-task validation suite had 80%-power MDE ≈ `+0.054–0.060` (`sd_task = 0.187`), whereas late-generation true improvements averaged `+0.007–0.012` (rejecting 4/6 truly better dev-best candidates in D1).
   - **Search exhaustion / 1-step ceiling:** Starting from `greedy` on single-horizon `B=16`, a single mutation (`add(m, sd)`) exhausted most headroom in G0–G1.
   - **Degenerate weakness discovery (D3):** `64/64` Stage 11 generations diagnosed `coverage/S` (`43 MATH`, `18 REPAIR`, `3 CAUSAL`; `0` identification failures).
   - **Semantic clone waste:** `6.19/48` (12.9%) candidates per generation were exact semantic clones of the incumbent (`12/64` gens had `dev_best == dev_incumbent`).
   - **Library causality (D2):** Hiding the inherited library caused no clear drop in retains (`3/36` available vs `2/36` hidden; `rep2` G4 `0/6` vs `0/6`).

## 2. Exploratory Pilot 1 (NOT Confirmatory, Preserved)

- Stored in `evidence/pilot/PILOT1_EXPLORATORY.json` (separate salt `S12-PILOT`; never touched confirmatory or test salts).
- Phase A (`ORIG`, `B ∈ {16, 32}`, `greedy` start, 6 gens): retained 2 improvements across 2 distinct weaknesses (`REPAIR/coverage_starvation` → `CAUSAL/ident_error`).
- Phase B (`SCHED/ROUTE`, `B ∈ {20, 36}`, 5 gens): negative/null transfer on `ucb1` start (`B_FULL` 1 retain vs `B_NONE` 2 retains), diagnosing credit pollution and unconditioned priors, which motivated Stage 12's weakness-mode-conditioned delta credit, Bayesian inheritance shrinkage, and compositional primitive operators.

## 3. Preregistered Confirmatory Experiment (`evidence/main_0a04043/`)

- **Frozen commit before execution:** `0a040439c83626a3061c72cbcb846dd2a54b13b9` (`PREREGISTRATION.json` SHA-256 `a6f2bf09cfc73566c6d5cc7924e4d3b4b3c5fd3d29cf1e25d705e6e6f81e5bef`).
- **Planned vs actual reconciliation:** `144/144` lineages (`72` Phase A + `72` Phase B), `1,008/1,008` generations (`912` DSL hash-chained checkpoints + `96` LEGACY gens), `1,762,560/1,762,560` oracle runs. **Zero missing, zero duplicated, zero excluded runs.**
- **Bit-exact equal compute:** Phase A `14,592` runs/lineage across all 6 arms (`S12, S12_FROZEN, S12_NOLIB, S11_ORIG, RAND12, LEGACY`); Phase B `9,888` runs/lineage across all 6 paired arms (`B_FULL, B_META_ONLY, B_LIB_ONLY, B_NONE_ADAPT, B_NONE_FROZEN, B_PLACEBO`).
- **Full report:** [`evidence/main_0a04043/REPORT.md`](evidence/main_0a04043/REPORT.md).

### Preregistered Hypothesis Verdicts (No Thresholds Lowered)

| ID | Family | Hypothesis | Estimate (95% LB / p) | Verdict |
|---|---|---|---|---|
| **H1** | Phase A (Holm) | S12 strict multi-cycle repeatability ≥50% & > S11_ORIG | `3/12` (25%) vs `2/12` (+0.083, p=0.3925) | **NOT SUPPORTED** |
| **H2** | Phase A (Holm) | S12 > best fixed baseline on `(T_orig+T_budget)/2` | `+0.0460` (LB `+0.0348`, p=0.0000) | **SUPPORTED** |
| **H3** | Phase A (Holm) | S12 > S11_ORIG at equal compute | `+0.0056` (LB `-0.0122`, p=0.3077) | **NOT SUPPORTED** |
| **H4** | Phase A (Holm) | S12 > RAND12 at equal compute | `+0.0223` (LB `+0.0063`, raw p=0.0138 > Holm 0.0125) | **NOT SUPPORTED** |
| **H5** | Phase A (Holm) | S12 > LEGACY at equal compute | `+0.0222` (LB `+0.0040`, raw p=0.0188 > Holm 0.0167) | **NOT SUPPORTED** |
| **H6** | Phase B SO (Holm) | Primary SO: `B_FULL` > `B_NONE_ADAPT` retained cycles | `+0.250` (LB `-0.083`, p=0.1527) | **NOT SUPPORTED** |
| **H7** | Phase B SO (Holm) | Primary SO: `B_FULL` > `B_NONE_FROZEN` retained cycles | `+0.250` (LB `-0.083`, p=0.1612) | **NOT SUPPORTED** |
| **H8** | Phase B SO (Holm) | Pure process SO: `B_META_ONLY` > `B_NONE_FROZEN` cycles | `+0.417` (LB `+0.083`, raw p=0.0253 > Holm 0.0125) | **NOT SUPPORTED** |
| **H9** | Phase B SO (Holm) | Placebo control: `B_FULL` > `B_PLACEBO` cycles | `-0.250` (LB `-0.500`, p=1.0000) | **NOT SUPPORTED** |
| **H10** | Phase B SO (Holm) | Secondary unseen transfer: `B_FULL` > `B_NONE_FROZEN` test score | `+0.0139` (LB `+0.0038`, p=0.0078 ≤ Holm 0.0100) | **SUPPORTED** |
| **H11** | Non-negotiable | Task-resampled 200-null arm-permutation gate calibration | false-retain `10/200` (`0.050`, upper95 `0.0833 ≤ 0.085`), power `55/60` (`0.917 ≥ 0.85`) | **SUPPORTED** |
| **H12** | Non-negotiable | Ed25519 fail-closed auth (`5/5`) + real SIGKILL recovery + tamper refusal | All 5 negative auth tests + SIGKILL fresh-PID byte-identical + ledger reconciled | **SUPPORTED** |

## 4. Post-Hoc Diagnostic Findings & Transparent Discrepancy Disclosures (NOT Preregistered)

1. **Functional inheritance causal ablation (`evidence/main_0a04043/FUNCTIONAL_INHERITANCE_ABLATION.json`):**
   - Replacing every referenced primitive in final programs (`S12`, `B_FULL`, `B_LIB_ONLY`, `B_PLACEBO`) with `0.0` and `1.0` on untouched test tasks showed **`38/38` (100%) causally functional (`0` dead-code introns)** and **`35/38` (92.1%) causally beneficial** (ablating to `0.0` drops untouched test score by `-0.238` in `B_FULL`, `-0.164` in `B_LIB_ONLY`, `-0.314` in `B_PLACEBO`).
2. **Why `B_PLACEBO` matched/exceeded `B_FULL` (`1.42` vs `1.17` cycles):**
   - In `PHASE_A_ARMS`, `RAND12` ran with `library=True` and `meta_learn=True` under the same validated task-clustered gate, retaining 9 validated Phase A programs and populating a real validated primitive library (`8/8` causally beneficial primitives in `B_PLACEBO`, mean gain `+0.314` over `0.0` ablation). Thus `B_PLACEBO` acted as an unintended validated-library donor rather than an unstructured placebo. `H9` remains **NOT SUPPORTED** as preregistered; Stage 13 should use a truly scrambled/unvalidated placebo.
3. **Suggestive (exploratory, not confirmatory) second-order signal in `B_META_ONLY` and `B_LIB_ONLY`:**
   - Every inherited-knowledge arm (`B_FULL`, `B_META_ONLY`, `B_LIB_ONLY`, `B_PLACEBO`) achieved `12/12` lineages with ≥1 validated cycle (`0/48` total failures), vs `4/24` zero-cycle failures in non-inherited arms (`B_NONE_ADAPT`, `B_NONE_FROZEN`).
   - `B_META_ONLY` (zero library primitives; `16/16` purely novel structural cycles) achieved `4/12` strict multi-cycle lineages (vs `0/12` for `B_NONE_FROZEN`), highest unseen test mean (`0.8475`), raw `p=0.0253` on cycles, and exploratory test gain per 10k runs `+0.0196` (`p=0.0040`).
   - `B_LIB_ONLY` achieved `+0.50` cycles over `B_NONE_FROZEN` (exploratory `p=0.0082`, `12/17` cycles using causally verified functional inherited primitives).
   - None of these override the preregistered Holm-corrected `NOT SUPPORTED` verdicts on `H6–H9`.
4. **Independent Verifier Discrepancy (`VERIFY12.json`: `14/15` PASS, `1/15` FAIL):**
   - All **14/14** scientific, cryptographic, hash-chain (`132/132`), ledger (`1008/1008` commits, `1,762,560/1,762,560` runs), Phase B solution-reset, test-salt isolation, equal-compute, independent re-scoring (`105` unique DSL programs × `5` untouched test suites, **`0` mismatches**), and statistic-recount checks **PASSED**.
   - The **1/15 FAIL** is `run tree clean (frozen code): git_dirty=True`. **Root cause:** `run12.py` created `evidence/main_0a04043/` inside `experiments/stage_12/` and wrote `prereg_frozen.json`/`auth_ledger.jsonl` *10 lines before* checking `git status --porcelain .`, causing `git status` to detect the newly created output folder itself. `evidence/main_0a04043/console.log` confirms `git status --porcelain experiments/stage_12` was empty immediately prior to launching `run12.py`. Neither `RESULTS.json` nor `verify12.py` was edited after execution; the discrepancy is preserved and disclosed transparently.

## 5. What Remains Unproven (Closure Gaps)

- **Generational plateau NOT yet broken repeatably:** `3/12` (25%) `S12` Phase A lineages met the strict multi-cycle criterion (below the 50% target); most lineages still jump near the single-formula DSL ceiling in one structural edit.
- **Confirmatory second-order cycle-rate gain NOT yet established:** `H6, H7, H8, H9` were `NOT SUPPORTED` under Holm correction (only secondary unseen test score `H10` passed Holm). A higher-powered (`R=24–32`), truly scrambled-placebo Stage 13 experiment is required.
- **Synthetic scope & single-host execution:** Tasks remain synthetic best-arm identification problems; 0 independent external replications.
- **AGI: NOT ESTABLISHED. FULL RSI CLOSURE: NOT ESTABLISHED.**
