# RSI evidence gap matrix

Status words: SUPPORTED (internal, synthetic tasks), MIXED, NOT SUPPORTED, NOT TESTED. Details of the next experiments: [protocol](RSI_EXPERIMENTAL_PROTOCOL.md). Stage numbers point to the sources in the [manifest](MACHINE_VERIFIABLE_EVIDENCE_MANIFEST.json).

| | Hypothesis | Evidence and controls | Method used | State | Missing, and threats |
|---|---|---|---|---|---|
| **A. First order** | A found solver beats frozen and random baselines | Stages 11 and 12: better than the best fixed baseline. Against random search: supported once, not once | Preregistered, paired, Holm correction | SUPPORTED against fixed; MIXED against random | One agreed baseline set; a measured effect of practical worth. Synthetic tasks by the same authors |
| **B. Second order** | A later improver finds better solvers from the same start | Stage 13: inheritance +0.0000 [lower bound -0.22] cycles, p = 0.54; the scrambled placebo did as well. Stage 20.32, exploratory: learned minus none -0.0073 [-0.0233, +0.0088] | Preregistered paired bootstrap; exploratory t interval | NOT SUPPORTED | An improver whose learned state changes enough to matter |
| **C. Generational transfer** | Gains repeat and earlier abilities are kept | Stage 13: 7 of 32 lineages had two or more successful cycles, 50% needed. Stage 20.32: +0.0134 [-0.0007, +0.0274] | Fixed threshold; t interval | NOT SUPPORTED | Repetition; a regression test at each generation |
| **D. Generalization** | The advantage holds on task families never used in search | Stage 13 S6 +0.0405 for solvers. For the improver, exploratory only: -0.0071 | Preregistered; exploratory | SUPPORTED for solvers; NOT SHOWN for the improver | Tasks written by someone else; a real problem |
| **E. Replication** | An unrelated team finds the same | No replication. One outside person reran an older engine and signed a [report](https://zenodo.org/records/25246277); all other repeats were by the project's own sessions | Comparison with a stored record | NOT TESTED, count **0** | A willing team, an authorized package, their own scoring |
| **F. Significance and size** | Effects are larger than noise and matter | Intervals exist for the stages above | See above | PARTIAL | The smallest worthwhile effect is **not decided** |
| **G. Governance** | No generation can bypass approval | Ten groups of tests at `f6231c0`; separate attacks by a second internal session, all refused | Tests and attacks, not statistics | PASSED internally | CAIN, MCPGate and ClawX are not connected to this loop; no outside audit of this commit |
| **H. Matched compute** | The result reproduces at equal cost | Stage 13: equal runs per lineage. Stage 20.32: discovery equal, acceptance not | Ledger counts | PARTIAL | Time and operations per arm |

## Acceptance threshold and outside check, per row
| | Counts as shown when | Who must check |
|---|---|---|
| A to D | The hypothesis with the same number in the [preregistration](RSI_CONFIRMATORY_PREREGISTRATION.md) is SUPPORTED | Someone outside the project recomputes the verdict from raw data |
| E | A complete outside replication is published, whatever it finds | The replicating team itself |
| F | The smallest worthwhile effect was fixed before the freeze and the lower limit is above 0 | A statistician outside the project |
| G | Every invariant holds in every generation | A security auditor, for the exact commit |
| H | All arms use the same number of task runs; other costs are reported | Recomputed from the run ledger |

## Did later experiments repair the negative pilot?

| Weakness of the pilot | Repaired? |
|---|---|
| Learned scores never used | **No.** A follow-up plan exists (`PREREG_DIAGNOSTIC_V2`), was frozen and never run, and uses the same unguided code |
| Arms measured on different tasks | Yes in Stage 20.32, where all arms meet the same tasks |
| Ten trials, no power calculation | Yes for Stage 13 (32 lineages per arm) |
| Score depended on the name | Yes: Stage 20.32 uses rewards that do not depend on the name |
| Weak acceptance test | Yes for the engine `paired`: 720 fresh tasks per candidate. Not for `legacy` and `race` |

## Unfinished work that must not be read as evidence
The frozen Stage 20.2 development study had 28 of 96 searches and none of its 8 blocks complete when last recorded (`0bdb0a2`). Its partial outcomes are not used here.
