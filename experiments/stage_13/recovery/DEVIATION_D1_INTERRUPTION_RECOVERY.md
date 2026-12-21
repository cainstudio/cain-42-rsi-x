# Stage 13 deviation D1: the confirmatory run was interrupted and resumed

**Status:** disclosed before the resume and published before the run continued. No hypothesis, threshold, sample size, exclusion rule or analysis was changed.

## What happened

| Time (UTC, 2026-12-21) | Event |
|---|---|
| 18:04:13 | Freeze commit `1fe732d` (published to GitHub before the run) |
| 18:04:22 | Ed25519 grant `cain42_stage13_97376af2` issued, bound to prereg SHA-256 `97376af2…` |
| 18:04:27 | Confirmatory run started: `run13.py`, OUTDIR `/srv/cain42-stage13/main_1fe732d`, clean tree (`porcelain=0`) |
| 18:04:31–18:09:35 | Phase A finished: 32 lineages × 8 generations; all 256 generations committed to the ledger |
| 18:09 | Contamination audit of the scrambled placebo passed (`ok: true`, no collisions with validated content); Phase B started |
| 18:27:08 | Last checkpoint written. The run was a background task of a Claude Code session. That session ended when the operator's client device lost power, and the run's processes ended with it. The server itself did not reboot. |

## State at the interruption

From the read-only audit `RECOVERY_AUDIT_pre_resume.json`:

- **Authorization ledger:** hash chain valid offline, 257 events (1 GRANT_OPENED and 256 COMMIT_GEN), not closed.
- **Phase A:** 32/32 lineages complete. Every checkpoint chain is valid and equals its ledger commit.
- **Phase B:** of 192 planned lineages, 95 had started: 90 complete and 5 partial. 97 had not started. All 743 on-disk generations chain correctly from their recomputed genesis, and no `.tmp` files were left behind.
- Phase B progress by condition: A 32/32, B 32/32, C 24 complete + 3 partial, D 2 + 2, E 0, F 0. The frozen runner schedules arm by arm, so the interruption split along conditions. Every lineage is a deterministic function of its seeds (see below), so where the cut fell cannot change any result.
- **Nobody looked at Phase B outcomes before the resume.** The recovery audit read only hashes, generation counts and compute counters.

## Governance finding (recorded, not fixed in the frozen code)

`run13.py`, inherited from `run12.py`, commits Phase B generations to the ledger only after the whole parallel batch returns.

- The 743 Phase B checkpoints written before the interruption used **1,224,464 oracle runs that were not in the ledger** at that moment.
- Up to 6 in-flight generations (one per worker) had not reached a checkpoint, and their compute is lost. At about 1,648 runs per generation, that is roughly 10k oracle runs, which the ledger never records.
- Budget enforcement for Phase B therefore rested on the grant-level check done before launch, not on per-generation checks.

This is an **accounting-latency gap, not a budget breach**: the grant covers the full plan, and the ledger is completed when the batch returns. It is a governance defect to fix in the next stage, by calling `ledger.check_budget_before` and `record_commit` per generation, behind a single-writer lock.

## Recovery procedure (implementation deviation, not an analysis deviation)

The preregistration says: *"A lineage that crashes is resumed from its hash-chained checkpoint."* `run_lineage12` implements this per lineage. The frozen top-level runner has no run-level resume: it creates OUTDIR with `exist_ok=False`, and rerunning it would re-execute Phase A. Re-execution is forbidden because it would duplicate authorized work.

`resume13.py` is **generated** by `make_resume13.py` from the frozen `run13.py` `main()`, using five exact-match text patches:

| Patch | Change |
|---|---|
| R1 | Open the existing OUTDIR read-only. Its prereg copy, grant and public key must be byte-identical. The frozen paths (`run13.py`, `src/`, the prereg, `verify13.py`) must be unchanged since `1fe732d`. The ledger is reopened, re-verified, and gets a `RESUMED_AFTER_INTERRUPTION` event. |
| R2, R3 | `meta` records the original start time, the original run commit and the original clean-tree state. The interrupted launch could only have created OUTDIR after passing the frozen clean-tree check. The resume's own HEAD and cleanliness are recorded under `meta.resume`. |
| R4 | Phase A is **not re-executed**. All 256 checkpoints are reconciled against their ledger commits, and any mismatch aborts. |
| R5 | The contamination audit is recomputed and must be byte-identical to the pre-interruption file, or the run aborts. |

Everything after that runs the frozen code unmodified: the Phase B batch, untouched tests, gate calibration, governance and K1, and the analysis. Workers execute the frozen `run13.py`. Each Phase B lineage resumes from its last checkpoint, with the hash chain re-verified from genesis. The ledger then records all Phase B commits in sorted order, exactly as the frozen runner does.

## Evidence that resuming does not change results

`smoke_resume_test/` (smoke configuration; this is a test of the procedure, **not experimental evidence**):

- `run13.py` was SIGKILLed after 3 Phase B checkpoints, audited, then resumed with `resume13.py`.
- All 56 lineage files are **byte-identical** to an uninterrupted smoke run's, and so is every key of `RESULTS.json` outside meta, timing and ledger.
- The independent verifier `verify13.py --allow-smoke` gives **PASS 18/18** on the resumed run.

The reason is that all randomness in a generation is seeded from (search salt, lineage tag, generation index), and the full lineage state is part of each checkpoint.

## Preserved

`pre_interruption_state/` contains:

- the ledger at the interruption;
- the SHA-256 of every lineage file at the interruption;
- the console log;
- the six Phase B worker job files, which the resumed batch overwrites in OUTDIR.

Nothing was deleted or rewritten.
