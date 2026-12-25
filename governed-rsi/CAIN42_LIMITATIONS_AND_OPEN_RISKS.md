# Limits and open risks

25 December 2026. Most important first.

## Lesson of 25 December: passing tests were not enough
All 114 attack tests passed, and still a normal user could calculate without approval in three ways. Two programs may run without approval because they repeat known results, and the engine did not look at *how* they were started. The three ways are closed since `11b4491`: [report](https://github.com/cainstudio/cain-42-rsi-x/blob/c2414c1dbd97b2159a54c49e78313ee445e647ed/research/stage20_36_2/RSIX_ALLOWED_CHECK_BYPASS_2026-12-25.md).

**We found three holes in one day. Expect that there are more.** An outside review is needed before anyone relies on this.

## Governance
| Gap | What closes it | Needs |
|---|---|---|
| 24 files of two frozen engine copies have no check | keep them in one hashed archive that only the replay unpacks | approval, since frozen evidence moves |
| Later programs with several lineages (Stage 20.33) are not covered | bring the same check to that branch | approval for a code change |
| Approver, witness and author on one machine; no real key exists | approver key on its own device; witness under another administrator | people, a second machine, approval |
| Adoption is not connected to this gate | an adoption approval that names candidate, exam result and parent | approval for a code change |
| Python and system packages are not in the hash | record versions and hashes in approval and receipt, or run a fixed container image | approval for a code change |
| No operating-system isolation | separate user, no network, read-only files for each run | approval, and a machine |
| No outside security review | someone who did not write this tries to break it | an outside reviewer |

## Science
| Gap | Evidence today |
|---|---|
| Independent evaluation | Same author, same machine |
| Inheritance as the cause of gains | Preregistered comparison: no effect, 0.000, p = 0.54 |
| Improver that gets better at improving | +0.0018 [-0.0008, +0.0044] over a fixed improver: **not shown** |
| Growth over many generations | Plateau after generation 5; doubling the compute beats learning |
| Real tasks | All tasks are synthetic |
| Outside replication | None |

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · FULL RSI-X LOOP: NOT ESTABLISHED · INDEPENDENT EXTERNAL REPLICATIONS: 0**
