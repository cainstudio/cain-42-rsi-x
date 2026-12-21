# CAIN-42 Stage 10.14: Trust-Boundary Closure, Credential Containment & Independent Recovery Assurance

**Date:** 2026-12-21. **Branch:** `campaign-governed-rsi-stage10-14-2026-12-21`.

**Code under test:** `f523a8d7ba18875491f577fefba51c839a6de5ca`. Every 10.14 run used a frozen `git archive` export of this commit.

Later commits on the branch change only the publisher self-test (`245ee2d`), docs and evidence.

**Evidence:** `evidence/final_f523a8d/`.

> **Status:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E / BOUNDED RSI: NOT ESTABLISHED

## 0. Verdict

| Dimension | Status |
|---|---|
| **Engineering: governed-execution trust boundary (M3–M6)** | **PASS** for the stated threat model. Every inventoried path is enforced at the operation boundary (A) or disabled/fail-closed (B). Disk and root actors are detected (D). Adversarial 22/22, crash/restart 3/3, verifier PASS on all 28 exported runs (A16 FAILs by design, as a detection test), verifier tamper tests 20/20, publisher gate 12/12. |
| **Partial engineering support** | Residuals stated openly, none hidden:<br>• **R1:** an untrusted root agent (`opencode`) runs on the host and is not contained;<br>• **R2:** holding both keys plus root allows an undetectable forgery;<br>• SIGKILL is not power loss;<br>• no disk quota (G-2);<br>• one pre-existing regression failure. |
| **M1: environment containment** | Done (see `docs/CREDENTIAL_CONTAINMENT.md`), with residual R1. |
| **M2: credential security** | **INCOMPLETE. User action required.** Exposure is inventoried by fingerprint, and the shell-history password lines were removed. Revocation of 4 classic tokens (plus the Copilot OAuth token), password rotation and a fine-grained replacement token are pending. **Credentials are not claimed secure.** |
| **M7: clean-room reproduction** | Package published (`repro/`). **NOT REPLICATED:** no independent operator has run it. |
| **M8: publication** | Committed locally on the 10.14 branch. **Not pushed yet.** Pushing now would mean using a token this stage declares compromised. The push waits for the fine-grained token (M2 step 4) and explicit approval. `main` is untouched. |
| **Overall Stage 10.14** | **PARTIAL.** The engineering criteria are met. M2 and M8 are blocked on user action, and R1 is unresolved. |
| **Independent replication** | NOT REPLICATED |
| **Second-order RSI** | NOT ESTABLISHED (not tested by this stage) |
| **AGI** | NOT ESTABLISHED |

## 1. What changed architecturally (M3)

Stage 10.13 ran its governor *inside* the governed process, under the same UID as everything else. So the governed code could in principle:
- write the outdir and the ledger directly;
- redirect the ledger, key and token paths through environment variables (open item **4F.14**);
- override the clock (`RSIX_AUTH_NOW_UTC`);
- choose its own fault injection.

Stage 10.14 moves every authority decision out of the governed process:

```
 supervisor (root) ──config file (root 0600)──▶ broker (root, one per execution) ──▶ ledger/out/quarantine (root-only)
      │  SIGKILL at pause points / barrier            ▲ Unix socket 0600, owned by the execution UID
      │                                               │ SO_PEERCRED pid+uid+starttime must equal the registered child
      └──spawn──▶ governed run_all()  (fresh UID 641xx, no groups, no caps, no_new_privs, rlimits)
                    └─ client14 stub: sends requests; holds no key, no path, no token, no write permission
```

**Governor14** (in the broker) adds:
- signed-grant ⇔ ledger-row comparison;
- accounting equalities;
- supervisor-anchor rollback detection;
- per-slot single-use Ed25519 tokens with an `auth_id UNIQUE` consumption in the same transaction as the INTENT journal entry and the pinned manifest;
- COMPLETED_FROM_DISK, deterministic-only RESUME, QUARANTINE plus explicit **reauthorization**;
- restart and resume limits from the supervisor config only;
- `committed_content_mismatch` for a differing payload on a committed slot.

The full path list (TB01–TB29) with classes, enforcement points and tests is in `docs/TRUST_BOUNDARY_INVENTORY.md`. The authorization enforcement matrix is in the same file. The threat model is in `docs/THREAT_MODEL.md`.

## 2. Adversarial results (M4)

All tests use real OS processes: a root broker plus a child under a fresh UID. Each test is labelled with its fault source:
- **supervisor-delivered:** SIGKILL to the child's and the broker's process groups while the broker is held at a named pause point, including *inside* open SQLite transactions;
- **self-injected;**
- **external-tamper;**
- **none.**

Per-check detail is in `evidence/final_f523a8d/ADVERSARIAL_RESULTS.md` and `adversarial_results.json`. Highlights:

- **A01:** 25 direct-access attempts by the governed process were all denied by the kernel. They covered writes, renames, ledger, tokens, both private keys, broker config, anchors, quarantine, logs, code, setuid/setgid, SIGKILL of the broker, ptrace, broker memory and environ, PID 1, and another execution's socket. The supervisor observed from outside that the child had uid=gid=fresh, CapEff=CapBnd=0, NoNewPrivs=1 and no groups.
- **A02:** forged broker requests (commit over a committed slot, path escape, wrong binding, batch abuse, unknown op, unregistered barrier) were all rejected, with no state or budget change.
- **A03:** replay and stale reuse were refused:
  - consumed token swapped into another slot: `binding_mismatch:slot`;
  - reused auth_id: `authorization_replay`;
  - other run's token: `invalid_signature`;
  - same-authority token for another run: `binding_mismatch`;
  - foreign key: `invalid_signature`.

  Zero consumptions from refused attempts. The legitimate restart then completed.
- **A04:** an expired grant or token is refused even with the child setting `RSIX_AUTH_NOW_UTC=0`.
- **A05:** a same-UID fork was refused both before and while the parent was served (`PEER_REJECTED` journaled).
- **A06 / A13:** concurrency and duplicate recovery. A concurrent execution is refused (lock). A successor is refused while the predecessor process is alive. Of two simultaneous successors, exactly one recovers and one CRASH_DETECTED is recorded.
- **A07–A10 and A20:** crashes inside the authorization transaction, inside the COMMITTED-mark transaction, mid-write, after intent and inside the quarantine transaction. No crash lost or duplicated budget.
- **A11 / A12:** an interrupted batch and an interrupted nondeterministic generation were quarantined and failed closed. A restart without reauthorization was refused. The explicit reauthorization completed.
- **A14:** tampered artifacts and planted files were refused before any consumption.
- **A15:** budget inflation (ledger edit) gives `grant_tampered`. A counter reset gives a rollback or accounting failure. Genuine exhaustion gives `operation_budget_exhausted` at the 6th operation of a 5-operation grant.
- **A16:** ledger rollback gives `ledger_rollback_detected`. The verifier FAILs with V02, as designed.
- **A17:** self-injected crash, labelled as such.
- **A18:** 4F.14 closure. Child environment redirection, clock override, fault injection and limits were all ignored. A legacy in-process mode chosen by the child yields no output and no consumption.
- **A19:** a detached orphan daemon was detected under the execution UID and killed. It never wrote.
- **A21 / A22:** restart and resume limits stop crash loops.

## 3. Crash/restart at `post_G0_pre_G1` (3/3)

All three runs used actual `run_all()` and a supervisor-delivered SIGKILL to the child **and** the broker at the barrier. P2 is a fresh process under a fresh UID with a fresh broker. All 7 items were captured per run:

| Run | P1 pid/uid → rc (child, broker) | P2 pid/uid | G0 auth (cons#) | G1 auth | Budget after kill → final | Files | Verifier |
|---|---|---|---|---|---|---|---|
| run1 | 1940651/64312 → -9, -9 | 1940658/64313 | `ff77c17ff6d1` (2) | `f32a6a9db600` | 2 → 8 | 124 | PASS |
| run2 | 1940739/64314 → -9, -9 | 1940745/64315 | `d63fb0325038` (2) | `3112aca83e22` | 2 → 8 | 124 | PASS |
| run3 | 1940896/64316 → -9, -9 | 1940902/64317 | `7d86594dafa7` (2) | `215bdcd41938` | 2 → 8 | 124 | PASS |

In every run:
- G0 was durably committed before the kill;
- no process of P1's UID survived;
- P2 recovered prereg and G0 without consumption (same auth_id and consumption id; one G0 consumption in total);
- G1 was authorized by a distinct token and committed by P2;
- budget 8/8, 124 files, one CRASH_DETECTED, P2's parent recorded as P1;
- the independent verifier passed.

The recovered outputs equal those of an uninterrupted run, file for file. The one exception is the wall-clock `reports/summary.json:generated_at` (see `output_equivalence.txt`).

## 4. Recovery integrity with nondeterministic workloads (M5)

`evidence/final_f523a8d/RECOVERY_RECONCILIATION.md` lists every protected operation of every run with:
- its disposition;
- its auth_id and consumption number;
- which execution created the intent and which committed it;
- resume attempts, quarantine records and supersession links.

Rules, all verified by the offline verifier (V05–V11):
- **No silent regeneration.** An interrupted pinned operation is finished only if every pinned file is on disk (COMPLETED_FROM_DISK) or the recomputed manifest is byte-identical to the one pinned at consumption (RESUMED). Otherwise it is QUARANTINED: the files are moved out and hashed, and the execution fails closed.
- **No recharge.** Recovery never consumes. Budget spent on a quarantined attempt stays spent. Continuing requires an authority-signed `operation_reauthorization` naming the quarantined auth_id. That consumption is explicit and visible (A11, A12, A20: 9/9).
- **Batches are never resumed.** The real workload proves this matters: the analysis batch writes a wall-clock `generated_at`.
- **A crash during quarantine** (A20) leaves the files in the quarantine directory and the operation still INTENT. The next execution completes the quarantine and records the files moved by the killed attempt.

## 5. Standalone verifier (M6)

`verifier/verify14.py` is a single file using the standard library plus `cryptography` (Ed25519 only). It imports nothing from the runtime. Its checks:

| Check | Covers |
|---|---|
| V01 | seal |
| V02 | ledger chain and anchors (rollback) |
| V03 | grant |
| V04 | authorization bindings, expiry at consumption |
| V05 | budget |
| V06 | replay |
| V07 | manifest completeness and hashes, digest pinned at consumption |
| V08 | quarantine |
| V09 | lineage and execution identities |
| V10 | recovery correctness |
| V11 | fail-closed outcome |
| V12 | publication SHA256SUMS |

The supervisor seal is checked against key fingerprints published separately in `TRUSTED_KEYS.json`, so keys stored inside a run directory are not trusted on their own.

`verifier/tamper14.py`: 20/20.
- **Class i (8 tampers, no key):** every one is caught by the seal, plus the semantic check named in the table.
- **Class ii (10 tampers, attacker holds the supervisor key):** the attacker re-chains, re-anchors and re-seals. Every one is still caught, by V03, V04, V05, V08, V09, V10 or V11.
- **Two controls:** an unmodified run, and a re-seal with no semantic change. Both PASS.

This shows the failures come from semantic checks, not only from the seal.

**Clean-room self-check.** This is not independent replication. I ran reproduction step (1) of `repro/REPRODUCE.md` verbatim on a fresh clone of the branch, as an unprivileged UID (64999, no groups, no_new_privs) with an empty environment:
- `MANIFEST_OK`;
- 28/28 verifier verdicts as expected, with V12 checked against `SHA256SUMS.txt`;
- tamper 20/20.

The first attempt caught a real defect. The manifest listed a gitignored `__pycache__` file, so V12 failed on a clean clone. The manifest is now built from `git ls-files` (commit 9da69b2).

## 6. Publisher gate

`publish/publish14.py` refuses publication on any of these:
- DEV or non-ancestor source commits;
- any run failing re-verification by the committed verifier;
- any suite below passed == total;
- secret-scan hits (token formats, PEM private keys, `*.key` files, fingerprints of the known compromised secrets);
- overwriting existing evidence;
- any branch other than `campaign-governed-rsi-stage10-14-*` (never `main`).

`PUBLISH_OK` is written only after ls-remote **and** fetch-back match local HEAD. Self-test: 12/12. Attempt 1 scored 11/12: a shallow-repo artifact in the test, during which the publisher correctly wrote only `PUBLISH_FAILED`. It is preserved as `publisher_selftest_attempt1_11of12_FAILED.json`. The gate staged this evidence after re-verifying 28 runs and scanning 3426 files (0 hits). See `PUBLISH_GATE_REPORT.json`.

## 7. Regressions

The full Stage 10.13 evidence suite was re-run on the final code (`regression_10_13_suite/`, commit 245ee2d, clean tree before and after):

| Component | Result |
|---|---|
| Deadlock before/after | rc 0 |
| Auth before/after | rc 0 |
| Recovery vs replay | rc 0 |
| In-process crash/restart | 3/3 |
| Tamper | 3 × rc 0 |
| Negative tests | 28/28 |
| 10.13 publisher self-test | rc 0 |
| Legacy regressions | 9/10 |

The one regression failure is `campaign4f6/test_real_runner_block.py` (6/8). Its log is **byte-identical** to the Stage 10.13 evidence run, so it is pre-existing.

An earlier attempt of this suite is **invalid**: I edited a file during the run, which tripped the clean-tree check. It is recorded, not counted.

## 8. What is not claimed

The detailed limitations are in `docs/LIMITATIONS.md`. In short:
- no power-loss test;
- no independent replication;
- no claim that host-produced evidence is authentic beyond what residuals R1 and R2 allow;
- no claim that credentials are secure;
- no capability, RSI or AGI claim.

## 9. Remaining work to move from PARTIAL to PASS

1. **User:** revoke tokens `4cac0b32ba64`, `b41536467fcc`, `d9c8e890e258`, `099e730788c4` (and the Copilot OAuth token), and rotate both passwords. Then confirm. After that the agent removes the stored copies.
2. **User:** install a fine-grained token scoped to `cainstudio/cain-42-rsi-x` (Contents RW, Metadata R). Then approve the push. The agent then runs `publish14.py push` and verifies the remote commit (ls-remote, fetch-back, anonymous clone, verifier).
3. **User:** stop or confine the root `opencode` agent (R1), or re-run `run_campaign14.sh f523a8d …` on a host without it.
4. **Anyone independent:** run `repro/REPRODUCE.md` and publish the results. Until then the status stays NOT REPLICATED.

## Deliverables index

| # | Deliverable | Path |
|---|---|---|
| 1 | Technical report | `STAGE_10_14_REPORT.md` |
| 2 | Threat model | `docs/THREAT_MODEL.md` |
| 3 | Trust-boundary inventory | `docs/TRUST_BOUNDARY_INVENTORY.md` |
| 4 | Authorization enforcement matrix | `docs/TRUST_BOUNDARY_INVENTORY.md` §matrix |
| 5 | Adversarial results | `evidence/final_f523a8d/ADVERSARIAL_RESULTS.md`, `adversarial_results.json`, `crash_restart_results.json` |
| 6 | Recovery reconciliation | `evidence/final_f523a8d/RECOVERY_RECONCILIATION.{md,json}` |
| 7 | Verifier | `verifier/verify14.py` |
| 8 | Tamper results | `evidence/final_f523a8d/tamper_results.json`, `verifier/tamper14.py` |
| 9 | Reproduction instructions | `repro/REPRODUCE.md`, `repro/compare_outputs.py`, `run_campaign14.sh` |
| 10 | SHA256 manifest | `SHA256SUMS.txt` |
| 11 | Machine-readable results | `evidence/final_f523a8d/RESULTS.json` (+ all `*_results.json`, per-run `verifier_report.json`) |
| 12 | Limitations | `docs/LIMITATIONS.md` |
| + | Credential containment (M1/M2) | `docs/CREDENTIAL_CONTAINMENT.md` |
