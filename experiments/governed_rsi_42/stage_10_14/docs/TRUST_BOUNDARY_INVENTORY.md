# Stage 10.14 Trust-Boundary Inventory and Authorization Enforcement Matrix

This file covers Mission 3 (close 4F.14). Every path by which state could change without authorization has a class:

- **A, ENFORCED at the operation boundary:** the operation cannot happen without passing the check, and the check runs in the TCB (kernel or broker).
- **B, DISABLED / FAIL-CLOSED:** the mechanism was removed from the trusted path, or it always stops the execution without changing state.
- **D, DETECTED:** the actor is outside the prevention scope (root or disk access), so the runtime refuses to continue and the offline verifier reports FAIL.
- **R, RESIDUAL:** not closed. Stated openly, never hidden. See the bottom of this file.

Test IDs refer to `harness/adv14.py` (A01–A20), `harness/crash14.py` (run1–run3), `verifier/tamper14.py` (T00–T19) and `publish/test_publish14.py` (P00–P11).

## Trust-boundary inventory

| ID | Path to unauthorized change | Class | Enforcement point (actual boundary) | Tests |
|---|---|---|---|---|
| TB01 | Governed process writes or creates files in the protected output tree | A | Kernel DAC: `out/` is root-owned 0755; the child runs under a fresh UID with no groups and no capabilities | A01 (write_new_file, create_generation_dir), A19 |
| TB02 | Overwrite or rename a committed artifact | A + D | Kernel DAC (prevent). Broker re-hashes every committed artifact on recovery, so a disk tamper causes `committed_artifact_tampered` | A01, A14, T01–T04 |
| TB03 | Read or write the ledger | A | Kernel DAC: `ledger/` is root 0700 and `ledger.db` is 0600 | A01 (read_ledger, write_ledger) |
| TB04 | Read or forge authorization tokens | A | Kernel DAC (`tokens/` 0700) plus an Ed25519 signature checked by the broker with a root-held key | A01 (read_tokens, read_authority_private_key), A03(d) |
| TB05 | **4F.14:** environment redirection of the ledger, public key or token dir (`CAIN42_TRUSTED_LEDGER_PATH`, `CAIN42_AUTHORITY_PUBKEY_PATH`, `RSIX_AUTH_TOKEN_DIR`, `RSIX_GRANT_ID`, …) | B | The broker reads its config only from a root-only file written by the supervisor (`supervisor/broker_<exec>.json`, dir 0700) and ignores the child's environment. The child gets only a socket path | A18 |
| TB06 | Clock override (`RSIX_AUTH_NOW_UTC`) used to bypass expiry | B | Removed: governor14 uses only the broker's `time.time()` | A04 (with `RSIX_AUTH_NOW_UTC=0`), A18 |
| TB07 | Child-controlled fault injection (`RSIX_FAULT_INJECT`) or limits (`RSIX_MAX_EXECUTIONS`, `RSIX_MAX_RECOVERY_ATTEMPTS`) | B | Removed from the trusted path: pause points and limits come only from the supervisor config. The child-side test hooks (`RSIX_TEST_NONDETERMINISTIC_SLOT`, `RSIX_TEST_CHILD_SELFKILL_AFTER_COMMIT`) change only the child's *own* output or lifetime, which an untrusted child can do anyway; they confer no authority | A18, A12, A17 |
| TB08 | Legacy in-process governor (`RSIX_GOVERNOR=1`) or ungoverned mode selected by the child | B | No mode lets the child write `out/` (DAC). The verifier requires every registered execution to be `mode=broker` (V09). A legacy run yields no protected output and no consumption | A18b |
| TB09 | Forged broker requests from the registered child: commit over a committed slot, path escape, wrong slot/generation binding, batch write without a batch, batch write into protected prefixes, unknown ops, unregistered barrier | A | Broker plus governor14 authorize each request (`committed_content_mismatch`, `path_escape`, `binding_mismatch:*`, `write_outside_authorized_operation`, `batch_write_to_protected_state`, `unknown_operation`, `unregistered_barrier`) | A02 |
| TB10 | Another execution or another UID connects to a broker socket | A | Socket is 0600, owned by that execution's UID. Kernel DAC applies on connect | A01 (connect_other_execution_broker) |
| TB11 | Same-UID fork or grandchild uses the broker (cross-process authorization) | A | `SO_PEERCRED` pid and uid plus `/proc` starttime must equal the registered child, both before and while serving. Rejections are journaled as `PEER_REJECTED` | A05 |
| TB12 | Signals or ptrace against the broker, supervisor or PID 1; reading broker memory or environ | A | Kernel: different UID, no capabilities, Yama ptrace_scope=1 | A01 (signal_broker_sigkill, ptrace_attach_broker, read_broker_memory/environ, signal_pid1) |
| TB13 | Privilege escalation (setuid/setgid, setuid binaries, file capabilities) | A | `setpriv --no-new-privs --inh-caps=-all --bounding-set=-all --clear-groups`. Creds observed from outside by the supervisor (V09 rechecks the record) | A01 (setuid_root, setgid_root, creds), all runs |
| TB14 | Orphaned or background processes outliving an execution | A | Fresh UID per execution (never reused, checked against `/proc` and passwd), `killpg`, then `pkill -KILL -U <uid>`, then a `pgrep` check | A19, crash runs (check 2) |
| TB15 | Replay of a consumed authorization (same token, swapped token, reused auth_id) | A | Broker: `grant_consumptions.auth_id UNIQUE` (in the consumption transaction) plus per-slot signed binding | A03(a)(b), T10 |
| TB16 | Stale authorization reuse across runs or grants | A | Signed binding to outdir, grant_id, grant_sha256, experiment_id, source_commit and config_hash | A03(c1)(c2) |
| TB17 | Expired grant or token | A | Broker clock check at open and at consumption. The verifier rechecks consumption time against expiry (V04) | A04 |
| TB18 | Replay-induced state or budget change on restart | A | Operation journal in the same transaction as the consumption. COMMITTED is recovered without consumption. INTENT is resumed only if the recomputed manifest equals the pinned one. No second consumption without an explicit reauthorization | A07–A13, A17, run1–3 |
| TB19 | Recovery bypass (partial state presented as complete; planted files) | A | COMPLETED_FROM_DISK only if *every* pinned hash matches. Files in an uncommitted target cause `unaccounted_artifacts_present` | A08, A14 |
| TB20 | Nondeterministic workload interrupted, then silently regenerated | B | Pinned-manifest mismatch leads to QUARANTINED (files moved and hashed) and a fail-closed exit. The slot then requires a *reauthorization* token naming the quarantined auth_id. Budget stays spent | A12 |
| TB21 | Interrupted analysis batch re-derived under the old authority | B | Batches are never resumed: QUARANTINE, fail closed, then reauthorization | A11, A20 |
| TB22 | Concurrent executions or duplicate recovery | A | Exclusive `flock` held by the broker for the execution's lifetime (released by the kernel on SIGKILL). A successor is refused while the predecessor's process is alive (pid plus starttime) | A06, A13 |
| TB23 | Budget inflation by editing the ledger grant row or resetting counters | A (child) + D (disk) | Child cannot reach the ledger (TB03). On disk the broker compares against the authority-signed grant (`grant_tampered`) and checks accounting equalities and anchors (`budget_accounting_mismatch`, `ledger_rollback_detected`). Verifier checks V03 and V05 | A15, T10, T11 |
| TB24 | Ledger rollback or replacement with an older copy | D | Supervisor-held append-only anchors (root 0700, outside the ledger dir) are checked by the broker before every execution (`ledger_rollback_detected`) and by the verifier (V02) | A16, T06 |
| TB25 | Post-run modification of evidence (outputs, ledger, harness record, anchors, quarantine) | D | Supervisor Ed25519 seal over all of them. Key fingerprints are published separately (`TRUSTED_KEYS.json`, in the git commit). Semantic checks V02–V11 apply even under a forged seal | T01–T19 |
| TB26 | Compromised or careless publisher | A | `publish14.py` gate checks:<br>• real commit only;<br>• every run re-verified by the committed verifier;<br>• all suites passed == total;<br>• secret scan;<br>• no overwrite of existing evidence;<br>• push only to `campaign-governed-rsi-stage10-14-*`, never main;<br>• `PUBLISH_OK` only after ls-remote and fetch-back equal local HEAD | P00–P11 |
| TB27 | Restart or recovery loops | A | `max_executions` and `max_recovery` come from the supervisor config, enforced in the broker (`restart_limit_exceeded`, `recovery_attempts_exhausted`) | A21, A22 |
| TB28 | Symlink or path tricks in protected writes | A | The child cannot create entries in `out/` (DAC). The broker writes regular files via tmp plus `os.replace` and rejects `..` and absolute paths. `batch_write` resolves and requires the result to stay inside `out/` | A02 (path_escape), A01 |
| TB29 | Resource exhaustion by the child | A (partial) | `prlimit` sets NPROC 256, NOFILE 512 and CPU 300 s. Supervisor deadlines: child 240 s, broker 300 s, events 120 s. Disk quota is **not** limited (gap G-2) | design |

## Authorization enforcement matrix (protected operations)

| Operation | Who requests | Where authorized | Checks, in order | Budget effect | Recovery disposition |
|---|---|---|---|---|---|
| Execution open | supervisor, then broker | `Governor.__init__` (broker, root) | 1. ledger lock<br>2. integrity_check<br>3. event chain<br>4. anchor<br>5. signed grant equals ledger row equals issued copy<br>6. grant expiry and revocation<br>7. accounting equalities<br>8. restart limit<br>9. predecessor not alive | none | marks the predecessor CRASHED (`CRASH_DETECTED`) |
| `prereg` write | child, then broker `commit` | `_authorize` + `commit` | 1. path check<br>2. journal lookup<br>3. token signature<br>4. binding and kind<br>5. token expiry<br>6. auth_id unused<br>7. grant live<br>8. generation ≤ max<br>9. budget | +1, once (same transaction as the INTENT journal entry and the pinned manifest) | RECOVERED_COMMITTED (hashes re-verified; differing payload gives `committed_content_mismatch`) |
| `G0..G5` commit | child, then broker `commit` | same as prereg | same as prereg | +1, once | NEW / RECOVERED_COMMITTED / COMPLETED_FROM_DISK / RESUMED (deterministic only) / QUARANTINED, then REAUTHORIZED |
| `analysis` batch | child, then broker `begin_batch` / `batch_write` / `end_batch` | `_authorize` (kind=batch) + `batch_write` | as above; each file is recorded before it is written; protected prefixes are refused | +1, once | NEW / RECOVERED_COMMITTED / QUARANTINED, then REAUTHORIZED. Never resumed |
| Barrier | child, then broker | `barrier_record` | name registered, required slots committed and verified, supervisor release | none | — |
| Reauthorization | authority (supervisor) | broker `_load_token` | signed `operation_reauthorization` naming the quarantined auth_id, plus all the binding checks above | +1 (explicit, authority-issued) | supersedes the quarantine record |
| Evidence seal | supervisor | `Run14.seal` | — | none | verified by V01 |
| Publication | operator, then `publish14.py` | gate G1–G5, then push | see TB26 | none | `PUBLISH_OK` only after remote verification |

## Residual items (class R): not closed by this stage
- **R1: other root processes on this host.** An `opencode` agent was found running as root (M1). Root is the TCB here by privilege, but this process is not trusted and is not contained. It can read the authority and supervisor private keys, write the ledger, or push with host credentials. I did not stop it: it is unrelated to this work, and the rules forbid killing unrelated processes. Evidence produced on this host is authentic only if no such root process interfered. That cannot be shown from the evidence itself. **To close:** stop that agent, or rerun the campaign on a host where only the operator has root.
- **R2: holder of both private keys plus root.** This actor can forge an internally consistent run (see `THREAT_MODEL.md`). Mitigations, none of which is independent replication:
  - per-run fresh keys;
  - fingerprints published in the git commit;
  - a remote commit hash.
- **R3: credentials.** See `CREDENTIAL_CONTAINMENT.md`. Revocation and replacement are pending user action.
- G-1 (closed in this stage by A21/A22).
- **G-2: no disk quota** on the protected writes the broker makes on the child's behalf. The broker caps a single request at 64 MiB. The total is bounded only by the number of operations (8–9).
