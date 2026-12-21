# Key findings

## 1. A real first-order gain, then a plateau (RSI-X, 2026-12-18 to 20)
On a constructed synthetic benchmark, generation G5 beat G0 by **+0.106** sealed mean quality (95% CI [0.030, 0.183], 5 seeds).
All of the gain came at G0 to G1. G1 to G5 added **0.0**, and G10 reached 0.5723 versus 0.4584 at G0.
Raw: [`results/statistics/g5_vs_g0.json`](../results/statistics/g5_vs_g0.json), [`experiments/compounding/compounding.json`](../experiments/compounding/compounding.json).

## 2. Second-order improvement is not established
- Published run: +0.0098, CI [-0.031, 0.050], p=0.314: **inconclusive**.
- Campaign 2 (30 episodes): +0.0053, CI [-0.021, 0.031], p=0.332: **inconclusive**.
- Campaign 3: the selected policy fell **within the range of random policies**.
- The preregistered protocol rerun met its mechanical criteria (+0.042, CI [0.004, 0.083]). But its 5 reruns were bit-identical
  (determinism, not variance), and it contradicts the published run. The project's own verdict: **not established**.

Reports: [`experiments/higher_order_protocol_2026-12-20/REPORT.md`](../experiments/higher_order_protocol_2026-12-20/REPORT.md), [`CURRENT_STATUS.md`](../CURRENT_STATUS.md).

## 3. Finding E0: the legacy evaluator could not tell parameter mechanisms apart (2026-12-21)
On the three original task domains (20-32 options, budget 16), every legacy *parameter* mechanism spends its whole budget
in warm-up, so its strategy never runs. Four different strategies with the same id score **identically**. Meanwhile the same
mechanism under 20 ids varies by **0.11-0.16**, because the evaluator seeds its noise with the id. Consequences:
- differences between parameter mechanisms on those domains are noise;
- the headline numbers above were produced under that id-keyed noise and need re-measurement with common random numbers.
  They should be treated as **unverified** until then.

Reproduce: [`experiments/stage_11/E0_legacy_degeneracy.py`](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage11-2026-12-21/experiments/stage_11/E0_legacy_degeneracy.py) (Stage 11 branch).

## 3b. Stage 12: the first direct test of second-order improvement (2026-12-21)

[Status and full numbers](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage12-2026-12-21/experiments/stage_12/STAGE_12_STATUS.md). Preregistered and frozen before the run (commit `0a04043`).
144 lineages at equal compute. In the second-order phase, fresh lineages on unseen domains start from scratch, and
only knowledge is transplanted (process policy and/or library), never solutions.

| Result | Verdict |
|---|---|
| Beats the best fixed baseline (+0.046, lower bound +0.035) | **Supported** |
| Unseen-domain transfer with inherited knowledge (+0.014) | **Supported** |
| Gate calibration on a valid null (5.0% false retains, power 0.92) | **Supported** |
| Ed25519 authorization, SIGKILL recovery, tamper refusal | **Supported** |
| Repeated improvement cycles (≥ 50% of lineages) | Not supported (3/12) |
| Inherited knowledge raises the rate of later improvement cycles | Not supported after Holm correction (best raw p = 0.025) |
| Placebo control | **Invalid:** the placebo inherited a validated library from another search arm |

Verification. The original verifier gave 14/15; the one failure was a defect in the clean-tree check, and that result
is preserved. A corrected procedure run from a fresh anonymous clone passes, and is published as a separate artifact.
Stage 13 runs the decisive test: 32 paired lineages, six conditions, and an uncontaminated placebo.

## 4. Governance engineering that holds up under attack (Stages 10.13 and 10.14)
- **10.12 failed, and that was disclosed**: restarts were rejected, and later runs deadlocked.
- **10.13** fixed both root causes. In 3/3 real runs: the process is SIGKILLed between G0 and G1, a fresh process recovers G0
  without re-running it or charging budget twice, G1 gets its own signed authorization, and G1 to G5 commit.
- **10.14** moved all authority into a root broker. The governed code runs under a fresh unprivileged user ID per execution and
  cannot reach the ledger or keys. Results: 22/22 adversarial tests (165 checks), 3/3 crash/restart with new PIDs,
  20/20 tamper tests, and a standalone verifier (28 runs as expected). After publication, a fresh anonymous clone was
  re-verified: manifest of 6,907 files OK, verifier 28/28, tamper 20/20.

Evidence: [Stage 10.14 branch](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage10-14-2026-12-21/experiments/governed_rsi_42/stage_10_14).

## 5. Stage 11: attacking the limitation directly (in progress)
Stage 11 changes how improvement is measured:
- **common random numbers:** the score no longer depends on the mechanism id;
- **interpreted program search:** mechanisms are programs in a small language, interpreted rather than executed as Python;
- **library learning:** shared subprograms become new named primitives that later generations inherit;
- **a paired statistical retain/reject gate** on fresh validation tasks;
- **hash-chained, resumable lineages.**

**Preregistered experiment (2026-12-21, [report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage11-2026-12-21/experiments/stage_11/evidence/main_8638daf/REPORT.md)).** The plan, code and verifier were
frozen and pushed before the run (commit `8638daf`). Design: 6 arms, 8 independent lineages each, 8 generations, equal compute,
scored on untouched test tasks. An independent verifier with its own interpreter re-scored every program: PASS.

| Result | Verdict |
|---|---|
| Beats the best fixed baseline: +0.037 (lower bound +0.026) | **Supported** |
| Beats random program search at equal compute: +0.022 (lower bound +0.007) | **Supported** |
| Beats the legacy RSI-X loop | Not supported (+0.004). Re-scored fairly, the legacy loop is about as good |
| Library learning helps / weakness targeting helps | Not supported (+0.009 / +0.014) |
| Statistical gate validity | Not supported as preregistered: the preregistered null turned out to be a real difference. A post-hoc valid null puts false retains at 3.5-8% |
| Unseen budget and untouched domains (exploratory) | Positive (+0.025 / +0.032) |
| Crash-safe continuity: SIGKILL, fresh process, tampering refused | **Supported** |

**Closure gap, measured:** every retained improvement held up on untouched tasks (8/8). But 7 of 8 lineages improved once
and then stopped. One lineage found a new weakness and improved again using primitives it had invented and inherited:
the pattern full closure needs, seen once, not repeatably. Second-order improvement was not tested.
