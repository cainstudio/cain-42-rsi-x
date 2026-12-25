# CAIN-42 RSI-X: governed research on recursive self-improvement

**Can recursive AI improvement be made cryptographically governed, fail-closed and independently verifiable? FIRME AI is building and publishing the evidence.** RSI-X is FIRME AI CORPORATION's open experiment on recursive self-improvement. Every result is published, including the ones that went against us.

> **AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · FULL RSI-X LOOP: NOT ESTABLISHED · INDEPENDENT EXTERNAL REPLICATIONS: 0**

## Where the research stands, 25 December 2026

- **Solvers get better.** In several experiments the loop found better solvers than it started with, also on new tasks. Learned improvers beat the original with equal compute in 5 of 5 lineages.
- **The governed loop has run from end to end.** Five generations, 16 signed approvals, 3 adoptions, 2 refusals, score 0.692 to 0.915 on synthetic tasks.
- **No approval, no campaign: almost.** On its own branch, the engine asks for a signed, single-use approval before it calculates. 115 attack tests pass. On 25 December we found and closed three ways around the check that earlier tests had missed. Two frozen old copies still have no check. [Open risks](governed-rsi/CAIN42_LIMITATIONS_AND_OPEN_RISKS.md)
- **An improver that gets better at improving: not shown.** The larger repetition did not confirm the small gain of the first run. Doubling the compute still does better than learning.

All of this is our own work on synthetic tasks. Approver and witness ran on the same machine.

## Governed improvement: standard, evidence and open holes

**[Start here: governed-rsi](governed-rsi/README.md).** We wrote down 15 properties that a governed self-improving system should have, and scored ourselves: **7 met in our own tests, 6 in part, 2 not met. By our own standard, CAIN-42 does not comply yet.** We do not claim to be the first; [others published much of this earlier](governed-rsi/CAIN42_PRIOR_ART_AND_NOVELTY_AUDIT.md).

[Specification](governed-rsi/CAIN42_GOVERNED_RSI_SPECIFICATION.md) · [threat model](governed-rsi/CAIN42_THREAT_MODEL.md) · [claims and evidence](governed-rsi/CAIN42_RSI_EVIDENCE_REGISTRY.md) · [attack catalogue](governed-rsi/CAIN42_ADVERSARIAL_TEST_CATALOG.md) · [verify it](governed-rsi/CAIN42_GOVERNANCE_VERIFICATION.md) · [guide for outside reviewers](governed-rsi/CAIN42_INDEPENDENT_REPLICATION_GUIDE.md)

## All main results, newest first

| Date | Experiment | Result, 95% interval in brackets | Reading |
|---|---|---|---|
| 25 Dec | [Recursion repeated with 16 new lineages](https://github.com/cainstudio/cain-42-rsi-x/blob/76a20dd52dc4d89fa5c7df0a5fe4a6ba003adfe3/evidence/rsix/stage20/stage20.33-meta-learning/README.md#the-repeat-of-the-recursion-run-not-confirmed) | Each improver finds the next one, against a fixed improver: **+0.0018** [-0.0008, +0.0044] | **Negative.** An earlier small gain was not confirmed |
| 25 Dec | [Authorization check inside the engine, Stage 20.36.2](https://github.com/cainstudio/cain-42-rsi-x/blob/c2414c1dbd97b2159a54c49e78313ee445e647ed/research/stage20_36_2/RSIX_STAGE20_36_2_IMPLEMENTATION_REPORT.md) | 115 attack tests pass; 239 results published. [Three holes found and closed](https://github.com/cainstudio/cain-42-rsi-x/blob/c2414c1dbd97b2159a54c49e78313ee445e647ed/research/stage20_36_2/RSIX_ALLOWED_CHECK_BYPASS_2026-12-25.md) | **PARTIAL.** Two frozen engine copies have no check |
| 25 Dec | [Learned improvers against the original, equal compute, 5 lineages](https://github.com/cainstudio/cain-42-rsi-x/blob/76a20dd52dc4d89fa5c7df0a5fe4a6ba003adfe3/evidence/rsix/stage20/stage20.33-meta-learning/README.md) | Known kinds of task **+0.0186** [+0.0139, +0.0233], unseen kinds **+0.0146** [+0.0104, +0.0187] | **Positive, exploratory.** Doubling the compute still does better |
| 25 Dec | [Are learned improvers better at finding improvers?](https://github.com/cainstudio/cain-42-rsi-x/blob/76a20dd52dc4d89fa5c7df0a5fe4a6ba003adfe3/evidence/rsix/stage20/stage20.33-meta-learning/RESULTS.txt) | Against the original +0.0077 [+0.0036, +0.0118]; against blind search +0.0027 [-0.0025, +0.0078] | **Not shown** against blind search |
| 25 Dec | [Closed governed loop, 5 generations, Stage 20.33](https://github.com/cainstudio/cain-42-rsi-x/blob/e09e37a9b740ae3b022be6a1ceb12c51021e6aed/evidence/rsix/stage20/stage20.33-adaptive-improver/STAGE20_33_FINAL_REPORT.md) | 16 signed approvals, 3 solvers adopted, 2 candidates refused, score 0.692 to 0.915 | **Loop shown.** A better improver was not |
| 25 Dec | [Loop against a frozen improver, Stage 20.32](https://github.com/cainstudio/cain-42-rsi-x/blob/4d946848b0da71e9af4cc51260171397b06ca1cc/evidence/rsix/stage20/stage20.32-measurable-improvement/RESULT.txt) | +0.0134 [-0.0007, +0.0274] after 6 generations | **Not shown** |
| 23 Dec | [Where three second-order results came from](https://github.com/cainstudio/cain-42-rsi-x/blob/e49e58dd679c0f1297c8a4c00f3d167e4bae0f54/experiments/second_order_correction_2026-12-23/README.md) | They came from different code and baselines. Renaming a policy alone changes its score | **Correction** of our own results |
| 21 Dec | [Why recursion collapses, Stage 14](https://github.com/cainstudio/cain-42-rsi-x/blob/171aca5dc2006e7901f456578753026236a63076/experiments/stage_14/STAGE_14_DIAGNOSTIC_REPORT.md) | Chance of a genuine kept improvement: 0.47 before the first kept one, below 0.01 after it | **Diagnosis** |
| 21 Dec | [Preregistered test of second-order improvement, Stage 13](https://github.com/cainstudio/cain-42-rsi-x/blob/3f626d52df8ff55cc6447eaf8cef4287922f60a2/experiments/stage_13/evidence/main_1fe732d/REPORT.md) | Full inheritance against none: 0.000 more successful cycles per lineage, p = 0.54. New domains against the best fixed baseline: +0.040 | **Negative** on second order, positive on first order |
| 21 Dec | [Preregistered test, 144 lineages, Stage 12](https://github.com/cainstudio/cain-42-rsi-x/blob/9efed0e8d12cb24c92a90a7b8de5823f2b3c34a2/experiments/stage_12/evidence/main_0a04043/REPORT.md) | Against the best fixed baseline +0.046; repeated gains in 3 of 12 lineages, needed 6 | **Mixed** |
| 21 Dec | [First preregistered experiment, Stage 11](https://github.com/cainstudio/cain-42-rsi-x/blob/fb75a2dceeca7d2641a1d1a221c7ada7f42b4c5a/experiments/stage_11/evidence/main_8638daf/REPORT.md) | Against the best fixed baseline +0.037, against random search +0.022; library learning not shown to help | **Mixed** |
| 20 Dec | [Fresh sealed tasks, G10 against G0](https://github.com/cainstudio/cain-42-rsi-x/blob/166d0bbfdfbfb9353550d76c49640e945f66f398/experiments/pilot_sealed_holdout_2026_12_20/REPORT.md) | +0.1661 [+0.1137, +0.2203]; G10 against G5 +0.0200 [-0.0185, +0.0585] | **Positive** on first order, plateau after G5 |
| 20 Dec | [Campaigns 4B and 4C, choosing what to keep](https://github.com/cainstudio/cain-42-rsi-x/blob/60183b106ceb410a2bd7491a87d3efc09a7abcfb/experiments/campaign4c/CAMPAIGN4C_REPORT.md) | A cautious selection rule beat random by +0.036 [+0.014, +0.062] in 4B; the design in 4C did not beat random, -0.018 [-0.031, +0.002] | **Development only**, redesigned |
| 19 Dec | [Second-order tests C4 and SO2](https://github.com/cainstudio/cain-42-rsi-x/blob/c430266acc117c82b399e3de457535a258ce2726/experiments/so2_validated_confirmatory/REPORT.md) | +0.0014 [-0.050, +0.053] and +0.0140 [-0.018, +0.045] over the frozen improver | **Not supported** |
| 18 Dec | [Campaigns 1 and 2, G0 to G10](https://github.com/cainstudio/cain-42-rsi-x/blob/e49e58dd679c0f1297c8a4c00f3d167e4bae0f54/reports/CAMPAIGN2_REPORT.md) | Score 0.4584 to 0.5723, plateau after G5. Second order +0.0052 [-0.0206, +0.0309] | **First-order gain**; second order inconclusive |

**[Complete evidence catalogue](RSIX_COMPLETE_EVIDENCE.md)**: all 112 branches of this repository and the related public studies, each at a fixed commit. Newest work under review: [PR 13, authorization](https://github.com/cainstudio/cain-42-rsi-x/pull/13) · [PR 12, learned improvers](https://github.com/cainstudio/cain-42-rsi-x/pull/12) · [PR 11, closed loop](https://github.com/cainstudio/cain-42-rsi-x/pull/11).

## What outside auditors said

Grokbot, an external AI auditor working at our request, certified **reproducibility** in its twelfth audit on 25 December 2026, for the audited commits. Evidence integrity, library security and the overall release were **not certified** in that audit. [Scan 12](https://github.com/cainstudio/CAIN-42-INVESTOR-AND-TECHNOLOGY-OVERVIEW/blob/main/AUDIT_SCAN_12.md) · [all audits](https://github.com/cainstudio/CAIN-42-INVESTOR-AND-TECHNOLOGY-OVERVIEW/blob/main/AUDIT.md). In this repository the audited commit is [`e49e58d`](https://github.com/cainstudio/cain-42-rsi-x/tree/e49e58dd679c0f1297c8a4c00f3d167e4bae0f54). The work of Stage 20.33 and later is not covered. A certificate means that our numbers can be reproduced; it does not support RSI.

## Check it yourself

Needs Python 3.10 or newer and git. No account.

**Repeat the first two campaigns** and compare all results byte for byte, with forgery tests, about 90 seconds:

```bash
git clone https://github.com/cainstudio/cain-42-rsi-x.git && cd cain-42-rsi-x && bash quick_verify.sh
```

**Recompute the newest results** from the raw rows, a few seconds:

```bash
git clone -b stage20.33-meta-learning https://github.com/cainstudio/cain-42-rsi-x.git rsix-new && cd rsix-new
python3 -B evidence/rsix/stage20/stage20.33-meta-learning/results.py
```

**Not working at the moment:** the older 30-second audit kit and its daily GitHub run. They need a second evidence repository, which the owner made private on 25 December 2026 to protect proprietary code. The daily run therefore fails; that is a missing download, not a wrong number. The [last full report](https://github.com/cainstudio/cain-42-rsi-x/blob/stage17-kit-integrity-2026-12-23/independent_audit/docs/LATEST_AUDIT_REPORT.md) is still public.

For a real replication, by another group: [replication package](EXTERNAL_REPLICATION_PACKAGE.md).

## What is not solved

1. No result shows that the improver itself improves over generations.
2. More compute beats learning so far.
3. In the first engine a score depends on the name of a candidate. New measurements remove that; the old results are kept and marked.
4. All tasks are synthetic.
5. Approver, witness and author are not separated yet, and nobody outside has replicated anything.
6. The approval check does not cover two frozen copies of the engine, and nobody outside has tested it.

**Next:** a preregistered campaign that decides whether learning beats blind search. It is prepared, and needs the owner's signature before it can start. [Plan](https://github.com/cainstudio/cain-42-rsi-x/blob/76a20dd52dc4d89fa5c7df0a5fe4a6ba003adfe3/evidence/rsix/stage20/stage20.33-meta-learning/NEXT_RESEARCH.md)

## How it works

`propose → approve → evaluate → adopt or refuse → inherit → repeat`

The improver proposes changes to a solver or to its own search method. An exam on new tasks decides. Every start and every adoption needs an approval and leaves a record. The improver cannot change its exam, its compute or its permissions.

| Folder | Content |
|---|---|
| `improver/`, `run_rsix.py`, `run_campaign2.py` | The first public engine, Campaigns 1 and 2 |
| `generations/`, `results/`, `reports/` | Their records, G0 to G10 |
| `experiments/` | Later tests and corrections |
| `verification/` | Checkers and forgery tests |

More: [limits](LIMITATIONS.md) · [open points from the audits](REMEDIATION_REGISTER.md) · [investor overview](https://github.com/cainstudio/CAIN-42-INVESTOR-AND-TECHNOLOGY-OVERVIEW) · [documentation site](https://cainstudio.github.io/cain-42-rsi-x/) · [previous front page, 24 December](docs/README_2026-12-24.md) · [contact](https://www.linkedin.com/in/vicentenoriega)
