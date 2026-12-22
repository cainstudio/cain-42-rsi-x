# Claims and steps not yet independently reproducible

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**

## Claims at L1 only (integrity checked, calculation not recomputed)

| Claim | What blocks L2 | What would unblock it |
|---|---|---|
| S14-A5 (paired arms did not share randomness) | needs re-execution of the CAIN engine with altered RNG tags | an auditor running the public Stage 14 code themselves, or an independent reimplementation |
| RSIX-LINEAGE | a lineage is a structural record (6 inheritance entries); there is no statistic to recalculate | not applicable beyond integrity |
| RSIX-TRANSFER | transfer scores are published as means only (no per-seed values) | publication of per-seed transfer scores |
| RSIX-INVENTION | "invented" vs "adopted" counts are provenance assertions that need the CAIN engine to re-derive | an independent re-run of the invention engine |
| S15-PROP | no Stage 15 result exists | not applicable (no experiment) |

Raised to L2 in Stage 18 by check C21: HDA1-CONF (600 raw rows from `cain-42-rsi-mission-2026-12-12`), S12-SO (H11 from 260 calibration rows; H3-H9 from per-lineage values), RSIX-SOLVER, RSIX-SO, RSIX-COMPOUND (per-seed / per-episode values). Their limitations are recorded in `registry/claims.json`.

## Steps no claim has passed (all claims)

- **L3, independently reproduced.** No independent party has re-run any experiment. The Stage 18 frozen-seed replay of RSI-SO-1 (160/160 rows identical) was run by the authoring AI system on CAIN's own code, so it is not L3.
- **L4, independently replicated.** Needs an independent group with its own experiment. None exists for any claim.

## Limits inside the L2 claims

- The raw rows are CAIN outputs. L2 shows the published arithmetic follows from them, not that they are genuine.
- Bootstrap intervals use a different resampling stream, so they are reported, not asserted.
- Stage 13 per-cycle success labels and checkpoint hashes are taken as given (see `DEPENDENCY_MAP.md`).

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**
