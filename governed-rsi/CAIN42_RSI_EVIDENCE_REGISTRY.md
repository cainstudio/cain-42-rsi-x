# Evidence registry

Every claim, its evidence at a fixed commit, and its status. A governed run is **not** evidence that a system improves itself recursively.

## The loop, step by step
| | Step | Status | Evidence |
|---|---|---|---|
| A | Candidates are generated | **Shown** | [Campaigns 1 and 2](https://github.com/cainstudio/cain-42-rsi-x/blob/e49e58dd679c0f1297c8a4c00f3d167e4bae0f54/reports/CAMPAIGN2_REPORT.md) |
| B | Runs need a signed approval | **Shown in tests**, test keys only | [Attack report](https://github.com/cainstudio/cain-42-rsi-x/blob/c2414c1dbd97b2159a54c49e78313ee445e647ed/research/stage20_36_2/RSIX_ADVERSARIAL_SECURITY_TEST_REPORT.md) |
| C | The engine enforces it | **Partly**: two frozen copies have no check | [Paths](https://github.com/cainstudio/cain-42-rsi-x/blob/c2414c1dbd97b2159a54c49e78313ee445e647ed/research/stage20_36_2/RSIX_COMPLETE_EXECUTION_PATH_ENFORCEMENT_MATRIX.md), [open risks](CAIN42_LIMITATIONS_AND_OPEN_RISKS.md) |
| D | Independent evaluation | **Not shown** | Exam is separate code by the same author, on the same machine |
| E | Approved adoption or refusal | **Shown once**, older approval system | [Stage 20.33 loop](https://github.com/cainstudio/cain-42-rsi-x/blob/e09e37a9b740ae3b022be6a1ceb12c51021e6aed/evidence/rsix/stage20/stage20.33-adaptive-improver/STAGE20_33_FINAL_REPORT.md): 3 solvers adopted, 2 candidates refused |
| F | Inheritance causes later gains | **Not shown** | [Lineage is recorded](https://github.com/cainstudio/cain-42-rsi-x/blob/e09e37a9b740ae3b022be6a1ceb12c51021e6aed/evidence/rsix/stage20/stage20.33-adaptive-improver/IMPROVEMENT_LINEAGE.json); the [controlled test](https://github.com/cainstudio/cain-42-rsi-x/blob/3f626d52df8ff55cc6447eaf8cef4287922f60a2/experiments/stage_13/evidence/main_1fe732d/REPORT.md) found no effect |
| G | Second-order improvement | **Not shown** | [Repetition with 16 lineages](https://github.com/cainstudio/cain-42-rsi-x/blob/76a20dd52dc4d89fa5c7df0a5fe4a6ba003adfe3/evidence/rsix/stage20/stage20.33-meta-learning/README.md) |
| H | Sustained growth over generations | **Not shown** | Plateau in [Campaign 2](https://github.com/cainstudio/cain-42-rsi-x/blob/e49e58dd679c0f1297c8a4c00f3d167e4bae0f54/reports/CAMPAIGN2_REPORT.md) |
| I | Independent reproduction | **Not shown** | 0 outside replications |

## Can the loop be bypassed?
| Requirement | Status |
|---|---|
| Unapproved candidates cannot run | **In part.** Refused in the current engine on every path we tested; not in the two frozen copies |
| Refused candidates cannot be adopted | Shown in the Stage 20.33 tests; not yet part of the new gate |
| Adoption cannot skip the record | Shown in the Stage 20.33 tests with a witness on the same machine |

## Public claims
| Claim | Status |
|---|---|
| A: these governance functions exist and pass their tests, with published gaps | **Supported** |
| B: FIRME AI is developing a specified approach | **Supported**, draft |
| C: first in history | **NOT ESTABLISHED**, [why](CAIN42_PRIOR_ART_AND_NOVELTY_AUDIT.md) |

Negative results are kept. The [complete catalogue](../RSIX_COMPLETE_EVIDENCE.md) lists every branch and study.

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · FULL RSI-X LOOP: NOT ESTABLISHED · INDEPENDENT EXTERNAL REPLICATIONS: 0**
