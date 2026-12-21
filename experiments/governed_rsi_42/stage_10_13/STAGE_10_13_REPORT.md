# Stage 10.13 — Recovery failure repair and fault-tolerant generational execution

**Verdict: PASS (scoped).** On one host (the LA node), crash/restart recovery across the registered
post-G0/pre-G1 boundary worked in **3/3** real `run_all()` experiments, all 28 negative tests failed
closed (or recovered) as specified, and the standalone verifier passed every run while rejecting
18/18 tampered copies of each one. Scope and open limits are listed at the end. They are part of
the verdict.

Public status is unchanged: **AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E / BOUNDED RSI: NOT ESTABLISHED.**
This stage concerns execution reliability and governance. It makes no capability claim.

- Code under test: commit `7abde092c9866c4b84cb48146aededc58ba03e60` (branch
  `campaign-governed-rsi-stage10-13-2026-12-21`, based on Stage 10.11 `73f2edd`).
- All evidence was produced by `run_evidence_campaign.sh` from that clean commit
  (`evidence/final_7abde09/CAMPAIGN_STATUS.json`; tree verified clean before and after).

---

## 0. Stage 10.12 did NOT pass (preserved evidence)

Archived before any change. Unredacted originals are on the node; a redacted copy with hashes is in
`evidence/stage10_12_failure_archive/` (see its README).

| 10.12 item | What actually happened |
|---|---|
| 10.12 (first run, 00:53Z) | Completed with `all_ok: false`. All 3 restarts were rejected with `already_consumed_for_target` at `preregistration_write`. G1 was never produced. |
| 10.12b (00:54Z) | Deadlocked. The child exited (rc 1) before the FIFO barrier. The parent stayed blocked in `open(fifo)` (`wchan=wait_for_partner`) for ~10 h. The result file is 0 bytes. |
| 10.12c (01:27Z) | The same deadlock, also with a 0-byte result. |
| Publication | None. No stage10-12 branch exists on the remote. The README row on `main` still says "PARTIAL (in progress)". The auto-publisher (`publish_10_12.sh`) was still waiting for the 10.12c result file when this stage began. |

**Additional finding about 10.11:** `run_rsix.py` at the published 10.11 commit `73f2edd` contains **no
barrier code**, yet the 10.11 harness waits on a FIFO barrier with a blocking `open()`. The 10.11 results
therefore came from uncommitted code and cannot be reproduced from that commit. Running that harness
against the committed code would hang the same way 10.12b/c did.

## 1. Root cause: FIFO deadlock (10.12b/c)

Exact failure, recovered from the dead children's stderr. The stuck parents still held the read ends
of the children's stdout/stderr pipes, so the data was still in the kernel buffers:

```
File "/tmp/opencode/cain-42-rsi-x/run_rsix.py", line 369
  now_utc=float(_os0.environ.get('RSIX_AUTH_NOW_UTC']) if ...
SyntaxError: closing parenthesis ']' does not match opening parenthesis '('
```

- The uncommitted "prereg-recovery fix" to `run_rsix.py` (mtime 00:54:20Z, 8 s before 10.12b started)
  contained a bracket mismatch. The child died at `from run_rsix import run_all` with exit status 1
  (zombie exit code 256), before it reached the barrier.
- The parent ran `with open(fifo, 'r')`. A FIFO open blocks until a writer appears, and no writer ever
  appeared. Nothing watched the child. Its stderr went to a `PIPE` that nobody read. No timeout existed
  anywhere.
- **Before/after evidence.** `harness/deadlock_repro_before_fix.py` runs the original harness against
  commit 106f5ea plus the archived broken file. After 1 s the child is a zombie and the parent is in
  `wait_for_partner`; it is still there at the deadline (`deadlock_before_fix.json`, reproduced=true).
  Negative test **N01** runs the same broken file under the new supervisor, which reports
  `child_exited_before_barrier`, rc=1, with the SyntaxError line, in **0.24 s**.

**Fix (`src/bounded_proc.py`):**
- The parent opens the FIFO `O_RDONLY|O_NONBLOCK` before spawning the child.
- Each 20 ms tick, the parent polls both the FIFO and `child.poll()` under hard deadlines.
- Child output goes to files.
- The child runs in its own session, and its whole process group is SIGKILLed on any failure or timeout.
- The child side opens the FIFO `O_WRONLY|O_NONBLOCK` with a bounded retry (ENXIO), and waits a bounded
  time for the kill or release, exiting 4 otherwise.

Limits: experiment ≤ 600 s, child lifetime ≤ 240 s, FIFO wait ≤ 120 s, child barrier wait ≤ 60 s,
≤ 2 recovery attempts per operation, ≤ 4 executions per ledger. All are enforced in code.

## 2. Root cause: `already_consumed_for_target` on restart (10.12)

- `run_all()` had no recovery model: a restarted process executes from the top.
- Its first protected mutation is the preregistration write. The grant ledger's uniqueness rule on
  `(grant, operation, target_state, generation)` then correctly sees an identical consumption that
  already exists.
- The ledger could not tell three cases apart:
  - an unauthorized replay;
  - a legitimate re-entry into an operation that was authorized and committed;
  - an operation authorized whose writer crashed before committing.
- So it refused every one of them, permanently blocking recovery.
- One grant also authorized every operation, so "distinct authorization per generation" did not exist.

The attempted 10.12 fix (skip the prereg/G0 if the file exists) would also have been unsafe:
file existence is not authorization, so a planted file would have bypassed the ledger. Negative test N13
shows that the new code refuses this case.

**Before/after evidence (`auth_before_after.json`):** both halves use the same crash position, the same
ledger and the same output directory.

| | P1 | P2 (fresh process, same ledger + outdir) | consumptions P1 → P2 |
|---|---|---|---|
| Before (106f5ea code) | Commits prereg+G0..G5, then crashes (rc 1) | rc 1, `already_consumed_for_target` @ `preregistration_write` | 23 → 23 |
| After (7abde09) | Commits prereg+G0..G5, then SIGKILL (rc −9) | rc 0; prereg and G0–G5 RECOVERED_COMMITTED without consumption; only `analysis` consumed | 7 → 8 |

**Fix (`src/gen_governor.py`, `src/authority.py`).** Every protected operation is a journaled
operation with its own Ed25519-signed, single-use authorization:

| Situation | Outcome | Budget |
|---|---|---|
| No journal entry, valid token | `NEW`: consume once, pin the content manifest, write, commit | +1 |
| Journal `COMMITTED`, same token, disk matches manifest | `RECOVERED_COMMITTED`: verify only | 0 |
| Journal `INTENT` (writer died), same token, recomputed content matches the pinned manifest | `RESUME_INCOMPLETE`: finish writing (bounded attempts) | 0 |
| Token already bound to another operation | `authorization_replay` (fail closed) | 0 |
| Operation already authorized, different (even validly signed) token | `duplicate_generation` (fail closed, token not consumed) | 0 |
| Token for another slot/target/outdir/grant/commit/config | `binding_mismatch:*` (fail closed) | 0 |
| Token or grant not signed by the authority key | `invalid_signature` (fail closed) | 0 |

Recovery cannot create authority. Executions receive only the authority's public key, and every token
is minted by the private-key holder. Recovery cannot replenish budget either: no recovery path writes a
consumption, and on every start the governor checks
`consumed_operations == #consumption rows == #journal ops == #AUTH_CONSUMED events ≤ max`
against the signed grant. An exclusive `flock` (released by the kernel on SIGKILL) makes "the previous
holder is dead" a sound precondition, and a hash-chained event log records lineage.

**Recovery vs replay on one ledger (`recovery_vs_replay.json`):**

| Step | Result | Budget |
|---|---|---|
| P1 | SIGKILL at the barrier | 2 |
| P2 | G0 token in the G1 slot → `binding_mismatch:slot` | 2 |
| P3 | Genuinely signed G1 token for a different outdir → `binding_mismatch:outdir` | 2 |
| P4 | Genuine G1 token → recovery rc 0; G1 is consumed by P4's execution | 8 |
| P5 | New validly signed G1 token via direct `Governor.commit` → `duplicate_generation` | 8 |
| P6 | Replay of every consumed token → rc 0, zero new consumptions | 8 |

## 3. Three crash/restart experiments (actual `run_all()`)

Each run had its own authority keypair, signed grant (`max_operations = 8`, exactly the number of
protected operations), ledger, output directory and processes.
P1 = fresh process with the barrier armed. P2 = fresh process with no barrier.

| Run | G0 durable at barrier | SIGKILL | P1 pid → P2 pid | Consumptions at barrier → final | G0 duplicated / recharge | G0 auth → G1 auth (distinct, signed) | G1 | Verifier |
|---|---|---|---|---|---|---|---|---|
| run1 | prereg+G0 COMMITTED; disk = ledger manifest | rc −9; ledger/files identical after kill | 1913103 → 1913104 | 2 → 8 of 8 | no / no | `8f94501c…` → `0c112740…` | COMMITTED by P2 | PASS 11/11 |
| run2 | same | rc −9; unchanged | 1913179 → 1913180 | 2 → 8 of 8 | no / no | `d4077c0e…` → `89e9ef19…` | COMMITTED by P2 | PASS 11/11 |
| run3 | same | rc −9; unchanged | 1913219 → 1913220 | 2 → 8 of 8 | no / no | `c15cfded…` → `b893236e…` | COMMITTED by P2 | PASS 11/11 |

Each run's 18 harness checks are in `evidence/final_7abde09/crash_restart/runN/harness_record.json`
(all true), along with raw stdout/stderr per process, ledger snapshots at the barrier, after the kill
and at the end, and the verifier output. Reconciliation per run: 124 files on disk = 124 ledger-manifest
entries; 8 consumptions = 8 journal ops = 8 AUTH_CONSUMED events; 24-event hash chain anchored at the
barrier and at the end by the harness. P2 recovered prereg and G0 with `RECOVERED_COMMITTED` and
consumed exactly G1..G5 + analysis.

## 4. Negative tests — 28/28 (`evidence/final_7abde09/negative_tests/NEGATIVE_TEST_RESULTS.json`)

| Test | Outcome |
|---|---|
| N01 dead child before FIFO barrier (exact 10.12 repro) | `child_exited_before_barrier`, rc 1, SyntaxError captured, 0.24 s |
| N02a missing FIFO writer (child alive, silent) | `barrier_wait_timeout`, group SIGKILLed, 3.1 s |
| N02b no FIFO reader (child side) | child exits 4 `barrier_no_reader` |
| N02c barrier never released (child side) | child exits 4 `barrier_release_timeout` |
| N03a/b corrupted ledger (page bytes / event row) | `ledger_corrupt` / `ledger_event_chain_broken`, rc 3 |
| N04a/b/c invalid authorization (foreign key / unsigned edit / missing) | `invalid_signature` ×2, `missing_authorization` |
| N05a/b replayed authorization (G0 token as G1 / token for other target) | `binding_mismatch:slot` / `:outdir` |
| N05c replay all consumed tokens after completion | rc 0, 8 → 8 consumptions (no new authority) |
| N06a/b duplicate generation (new valid token while INTENT / direct API after commit) | `duplicate_generation`, token not consumed |
| N07a/b interrupted commit (after intent / before commit mark) | P1 −9 → P2 resumes once, 8/8, verifier PASS |
| N08a/b restart after partial write (G1 after 3 files / analysis after 5 files) | resumes once, 8/8, verifier PASS |
| N08c partial write + tampered pinned manifest | `recovery_content_mismatch` |
| N09a/b/c budget manipulation (decrement / raise max / consistent row delete) | `budget_accounting_mismatch` / `grant_tampered` / `budget_accounting_mismatch` |
| N09d legitimately smaller grant (7 < 8) | `operation_budget_exhausted` at the 8th op; no analysis written |
| N10 concurrent recovery ×5 | exactly 1 winner each time; loser `concurrent_execution_lock_held`; 8/8; verifier PASS |
| N11 writer keeps crashing mid-G1 | attempts counted (2), then `recovery_attempts_exhausted` |
| N12 restart limit | 5th execution: `restart_limit_exceeded` |
| N13 planted artifact in G1 before restart | `unaccounted_artifacts_present` |
| N14 committed G0 tampered before restart | `committed_artifact_tampered` |

Every test ran within its time bound and left no surviving process (checked with `pgrep` per test).

## 5. Independent verifier

`verifier/verify_stage10_13.py` runs with `python3 -I`, imports nothing from the repository and
re-implements every check from the on-disk formats. It trusts only the authority public key and the
harness record: the supervisor's outside observations of pids, exit codes, and the chain heads and
G0 hashes at the barrier and at the end.

Checks: V01 ledger integrity · V02 event chain intact and anchored · V03 grant signed and unmodified ·
V04 authorizations signed and bound · V05 distinct authorization per operation · V06 budget accounting ·
V07 commit integrity · V08 no unaccounted artifacts · V09 process identity and recovery lineage ·
V10 crash at the registered boundary · V11 recovery without duplication or recharge ·
V12 interrupted operation resumed once.

Tamper tests (`verifier/tamper_tests.py`): an untampered control copy plus 18 tampers per run, all
rejected for the expected reason, for each of the 3 runs (19/19 ×3). While building the tamper suite,
it found a real gap in the first verifier version (T09: delete the crash event, then recompute a
self-consistent chain). It was fixed by anchoring the final chain head in the harness record and
requiring a matching `CRASH_DETECTED` event per crashed execution.

Reproduce (from a clone at the branch, Python ≥ 3.10 with `cryptography`):
```
experiments/governed_rsi_42/stage_10_13/run_evidence_campaign.sh /some/new/dir     # everything (~3 min)
python3 -I experiments/governed_rsi_42/stage_10_13/verifier/verify_stage10_13.py \
   --run-dir experiments/governed_rsi_42/stage_10_13/evidence/final_7abde09/crash_restart/run1 \
   --harness-record experiments/governed_rsi_42/stage_10_13/evidence/final_7abde09/crash_restart/run1/harness_record.json
python3 -I experiments/governed_rsi_42/stage_10_13/verifier/tamper_tests.py --run-dir <same run dir>
```
The published evidence omits authority private keys (verification needs only the public key) and FIFOs.

## 6. Regressions (re-run on 7abde09)

9/10 existing regression scripts pass, with output byte-identical to the pre-change baseline at
73f2edd. `campaign4f6/test_real_runner_block.py` fails 6/8 **both before and after** this change
(identical output; pre-existing and unrelated to this stage; still open). Legacy (non-governor)
guarded `run_all()` now completes. Before this stage it crashed on a missing directory at
`inventions/candidates`, which also meant a full governed G0–G5 + analysis run had never finished.
Generation outputs G0/G1/G5 are byte-identical between the legacy and governed modes, so the governor
does not change scientific outputs.

## 7. Publisher

`publish_10_12.sh` used `git push … || git push || true` and `git commit … || true`, wrote `DONE` after
those swallowed failures, and auto-pushed README edits to `main`. `publish/publish_stage10_13.py`:
- checks every step and has no force push;
- refuses `main` without `--allow-main`;
- reads the remote branch back (`ls-remote` must equal HEAD), fetches the commit back, and verifies
  every expected path's blob, plus a SHA-256 check through the GitHub API at the pushed commit;
- writes `PUBLISH_OK.json` only after all of that, and removes stale markers first.

Self-test (`publish/test_publisher.py`): 7/7 cases — normal push, remote-rejects hook, missing remote,
missing artifact, `main` refusal, stale marker followed by a failed push, nothing pushed when a
precheck fails.

## 8. Scope and open limits (part of the verdict)

1. **One host, one OS user.** The authority private key, the ledger and the child all live on the same
   machine under root. Signatures stop the governed code path from minting authority and make
   tampering detectable. They do not stop a hostile same-privilege process (4F.14 remains unresolved).
   The harness record is the external anchor and is produced on the same host.
2. **Not independent replication.** The verifier is independent of the code under test, but the same
   author wrote it and ran it on the same host. No third party has re-run this yet.
3. **One supervisor-delivered crash boundary** (post_G0_pre_G1). Four further crash points are covered
   by self-delivered SIGKILL fault injection (after_intent, mid_write, before_commit_mark, after_commit).
   Power loss or kernel crash (page-cache loss) was not tested; writes use fsync and the rollback
   journal with `synchronous=FULL`.
4. **Deterministic synthetic workload.** Recovery of an interrupted generation relies on recomputed
   content matching the manifest pinned at intent time. That holds here (verified byte-identical across
   runs). For a non-deterministic generation, resume would fail closed with `recovery_content_mismatch`,
   which is safe but not a recovery. The analysis batch is re-derived on resume under the same single
   authorization, and its content is pinned at commit, not at intent.
5. "Three independent experiments" means isolated keys, grants, ledgers, directories and processes, on
   the same host and the same code.
6. Pre-existing open failure: `campaign4f6/test_real_runner_block.py` (6/8).
