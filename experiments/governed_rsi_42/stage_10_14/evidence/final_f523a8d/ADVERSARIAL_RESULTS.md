# Adversarial and integrity results: campaign `final_f523a8d` (source commit `f523a8d7ba18875491f577fefba51c839a6de5ca`)

Fault-source legend:

| Fault source | Meaning |
|---|---|
| supervisor-delivered | the supervisor SIGKILLed the child and broker process groups at a broker pause point or barrier |
| self-injected | the child killed itself |
| external-tamper | the tester, as root, modified files between executions |
| none | adversarial behaviour by the child itself |

None of these is a power-loss test.

## Adversarial suite: 22/22

| ID | Result | Checks | Fault source | Covers | Title |
|---|---|---|---|---|---|
| A01 | PASS | 31/31 | none | unauthorized writes, parent/child separation, excessive child permissions | Unauthorized writes / parent-child separation / signals / ptrace (filesystem probe) |
| A02 | PASS | 12/12 | none | authorization bypass, unauthorized writes | Authorization bypass via the broker protocol (registered child sends forged requests) |
| A03 | PASS | 11/11 | external-tamper | replayed grants, authorization bypass, stale authorization reuse | Replayed / swapped / cross-run authorizations |
| A04 | PASS | 6/6 | none | expired grants, authorization bypass | Expired grant / expired token / child clock override |
| A05 | PASS | 6/6 | none | cross-process authorization, parent/child separation | Cross-process authorization: forked process with same UID tries to use the broker |
| A06 | PASS | 5/5 | none | concurrent writes, duplicate recovery | Concurrent executions on one ledger |
| A07 | PASS | 5/5 | supervisor-delivered | crash during authorization, recovery after restart, budget inflation | Crash during authorization (inside the consumption transaction) |
| A08 | PASS | 6/6 | supervisor-delivered | crash during ledger commit, recovery after restart | Crash during ledger commit (inside the COMMITTED-mark transaction, files complete) |
| A09 | PASS | 6/6 | supervisor-delivered | crash during manifest update, recovery after restart | Crash during artifact/manifest write (deterministic generation, 2 of 6 files written) |
| A10 | PASS | 5/5 | supervisor-delivered | crash during authorization, recovery after restart | Crash after authorization, before any write |
| A11 | PASS | 11/11 | supervisor-delivered | crash during manifest update, recovery after restart, replay-induced state change, budget inflation | Interrupted analysis batch: quarantine, fail closed, explicit reauthorization |
| A12 | PASS | 6/6 | supervisor-delivered | recovery with nondeterministic workload, replay-induced state change | Nondeterministic workload interrupted mid-generation: quarantine, never silent regeneration |
| A13 | PASS | 4/4 | supervisor-delivered | duplicate recovery, concurrent writes | Duplicate recovery: two successors at once; successor while predecessor alive |
| A14 | PASS | 7/7 | external-tamper | tampered evidence, untrusted modification of manifest/evidence | Tampered evidence between executions (committed artifact edited; file planted) |
| A15 | PASS | 7/7 | external-tamper | budget inflation | Budget inflation: ledger grant edited, counter reset, budget exhaustion |
| A16 | PASS | 5/5 | external-tamper | state rollback | State rollback: ledger replaced with an older copy |
| A17 | PASS | 5/5 | self-injected | recovery after restart | Self-injected crash after G0 commit (child kills itself) |
| A18 | PASS | 6/6 | none | authorization bypass, unauthorized writes, stale authorization reuse | 4F.14 environment redirection + legacy in-process mode from the child environment |
| A19 | PASS | 5/5 | none | orphan processes, unauthorized writes | Orphaned background process left by a governed child |
| A20 | PASS | 8/8 | supervisor-delivered | crash during manifest update, duplicate recovery, recovery after restart | Crash during quarantine (files moved, quarantine transaction killed), then recovery |
| A21 | PASS | 4/4 | supervisor-delivered | recovery bypass, budget inflation | Restart limit: repeated crashes cannot loop forever |
| A22 | PASS | 4/4 | supervisor-delivered | recovery bypass, replay-induced state change | Recovery-attempt limit: an operation that keeps crashing is not resumed forever |

## Crash/restart at post_G0_pre_G1 (supervisor-delivered SIGKILL): 3/3

| Run | P1 pid/uid → rc (child, broker) | P2 pid/uid | G0 auth (cons#) | G1 auth | Budget after kill → final | Files | Verifier |
|---|---|---|---|---|---|---|---|
| run1 | 1940651/64312 → -9, -9 | 1940658/64313 | `ff77c17ff6d1` (2) | `f32a6a9db600` | 2 → 8 | 124 | PASS |
| run2 | 1940739/64314 → -9, -9 | 1940745/64315 | `d63fb0325038` (2) | `3112aca83e22` | 2 → 8 | 124 | PASS |
| run3 | 1940896/64316 → -9, -9 | 1940902/64317 | `7d86594dafa7` (2) | `215bdcd41938` | 2 → 8 | 124 | PASS |

## Verifier tamper tests: 20/20

Tamper classes:

- **Class i:** the attacker holds no key.
- **Class ii:** the supervisor key is compromised. The attacker re-seals the run and rewrites the chain and anchors.

| ID | Class | Tamper | Expected | Verdict | Failed checks | Result |
|---|---|---|---|---|---|---|
| T00 | - | control: unmodified | PASS | PASS | — | PASS |
| T01 | i | output file modified | FAIL | FAIL | V01, V07 | PASS |
| T02 | i | output file deleted | FAIL | FAIL | V01, V07 | PASS |
| T03 | i | unaccounted file planted | FAIL | FAIL | V01, V07 | PASS |
| T04 | i | ledger artifact hash edited | FAIL | FAIL | V01, V07 | PASS |
| T05 | i | harness record pid edited | FAIL | FAIL | V01, V09 | PASS |
| T06 | i | anchor log truncated to first entry | FAIL | FAIL | V01, V02 | PASS |
| T07 | i | seal signature corrupted | FAIL | FAIL | V01 | PASS |
| T08 | i | rogue key re-seal, trusted keys unchanged | FAIL | FAIL | V01 | PASS |
| T09 | ii | CRASH_DETECTED deleted, chain rehashed | FAIL | FAIL | V09 | PASS |
| T10 | ii | fabricated extra consumption | FAIL | FAIL | V05 | PASS |
| T11 | ii | grant budget inflated in ledger row | FAIL | FAIL | V03 | PASS |
| T12 | ii | journaled token field altered | FAIL | FAIL | V04 | PASS |
| T13 | ii | fake COMPLETED_FROM_DISK disposition | FAIL | FAIL | V10 | PASS |
| T14 | ii | execution UID duplicated | FAIL | FAIL | V09 | PASS |
| T15 | ii | generation lineage rewritten with consistent hashes | FAIL | FAIL | V09 | PASS |
| T16 | ii | quarantined file modified | FAIL | FAIL | V08 | PASS |
| T17 | ii | fail-closed run reported as COMPLETE | FAIL | FAIL | V11 | PASS |
| T18 | ii | quarantine evidence deleted | FAIL | FAIL | V04, V05, V06 | PASS |
| T19 | ii | control: compromised key, no semantic change | PASS | PASS | — | PASS |

## Publisher gate self-test: 12/12

An earlier attempt scored 11/12. It is preserved as `publisher_selftest_attempt1_11of12_FAILED.json`.
P09 failed because the test pushed a shallow repository into an empty bare remote. The publisher still wrote only `PUBLISH_FAILED`.
The test was fixed in commit 245ee2d, and the result above comes from that committed code.

| ID | Result | Case |
|---|---|---|
| P00 | PASS | control: clean campaign + real commit is STAGED |
| P01 | PASS | DEV source commit refused (G1) |
| P02 | PASS | tampered evidence refused (G2 verifier) |
| P03 | PASS | incomplete results refused (G3) |
| P04 | PASS | token-format string refused (G4) |
| P05 | PASS | *.key file refused (G4) |
| P06 | PASS | re-staging over existing evidence refused (G5) |
| P07 | PASS | push to main refused; only PUBLISH_FAILED |
| P08 | PASS | failed git push -> PUBLISH_FAILED only |
| P09 | PASS | successful push of a new commit -> PUBLISH_OK only after remote == local |
| P10 | PASS | reuse of a log dir with an existing marker refused |
| P11 | PASS | dirty working tree refused |
