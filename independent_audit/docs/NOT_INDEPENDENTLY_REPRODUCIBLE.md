# Claims and steps not yet independently reproducible

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**

## Claims at L1 only (integrity checked, calculation not recomputed)

| Claim | What blocks L2 | What would unblock it |
|---|---|---|
| S14-A5 (paired arms did not share randomness) | needs re-execution of the CAIN engine with altered RNG tags | an auditor running the public Stage 14 code themselves, or an independent reimplementation |
| S12-SO (Stage 12) | not implemented in this kit | recompute Stage 12 statistics from its lineage records |
| RSIX-LINEAGE, RSIX-SOLVER, RSIX-SO, RSIX-COMPOUND, RSIX-TRANSFER, RSIX-INVENTION | not implemented; the main-branch result files are summaries, and their mapping to raw per-task scores is not documented | a documented schema linking summaries to raw scores, then recomputation |
| S15-PROP | no Stage 15 result exists; rev4 power simulations are not re-run here | not applicable (no experiment) |
| HDA1-CONF | raw HDA-1 confirmatory rows are in `cain-42-rsi-mission-2026-12-12`, outside the pinned package | add that repository to the pins and recompute |

## Steps no claim has passed (all claims)

- **L3, methodology independently implemented.** None of the search engines, gates, credit rules or task generators is reimplemented. An outsider can read and run the public CAIN code, but that is running CAIN, not independent implementation.
- **L4, fresh reproduction.** Needs oracle compute and, under project governance, authorization. Not attempted.
- **L5, independent external replication.** Needs an independent group. None exists for any claim.

## Limits inside the L2 claims

- The raw rows are CAIN outputs. L2 shows the published arithmetic follows from them, not that they are genuine.
- Bootstrap intervals use a different resampling stream, so they are reported, not asserted.
- Stage 13 per-cycle success labels and checkpoint hashes are taken as given (see `DEPENDENCY_MAP.md`).

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**
