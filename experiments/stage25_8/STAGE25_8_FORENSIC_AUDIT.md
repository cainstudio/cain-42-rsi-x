# STAGE25_8 Forensic Audit

Baseline: `9608c5e` (local=remote). Stage 25.1–25.7 evidence preserved. Frozen prereg SHA256 `f9f7dbe4...` unchanged. `experiments/campaign4f10/operation_auth.py` untouched.

## Class 1 executed (safe, bounded)
- Fresh clean clone of `9608c5e` reproduced existing suites (local same machine): offline verifier PASS, tamper PASS, governance unittest 25 PASS, verifier fixtures 18/18 PASS, adversarial v1 8/8 PASS, adversarial v2 7/7 PASS. Evidence: `STAGE25_8_REPRODUCTION_RESULTS.json`.

## Criterion audit (summary)

### A. Crash-recovery lifecycle — PARTIAL
- **Exists:** atomic SQLite ledger consume, hash-chain, fail-closed gateway.
- **Missing:** SIGKILL crash-injection matrix per lifecycle transition; durable execution-state machine (NOT_EXECUTED/EXECUTED/FAILED/OUTCOME_UNKNOWN); recovery verifier.
- **Root cause:** no lifecycle state model/harness.
- **Smallest fix:** add execution-state records + crash-injection harness (subprocess SIGKILL at marked points) + post-restart assertions.

### B. Synchronized revocation/expiration — PARTIAL
- **Exists:** expiry/revocation checks; atomic consume; cross-process consume smokes.
- **Missing:** deterministic barrier races, DB unavailable/corruption tests, linearization record.
- **Root cause:** opportunistic tests only.
- **Smallest fix:** multiprocessing barrier tests + fault injection.

### C. OS resource isolation in canonical launcher — PARTIAL/NOT_ENFORCED
- **Exists:** isolated demos (timeout/RLIMIT_CPU/RLIMIT_FSIZE PASS); nproc failed.
- **Missing:** canonical governed launcher wiring; memory/disk quota/network isolation; child inheritance proof.
- **Root cause:** no launcher integration; env lacks cgroup delegation/quota/netns guarantees.
- **Smallest fix:** launcher wrapper applying available rlimits+timeout+workspace bounds for canonical runner path; mark unavailable controls BLOCKED.

### D. Bounded execution-path reconciliation — PARTIAL
- **Exists:** targeted inventory; runner+op-context guards; legacy campaign2/3/4_dev fail-closed.
- **Missing:** runtime trace discovery; full per-path matrix; dedup legacy/canonical.
- **Root cause:** heuristic inventory, duplicated guards.
- **Smallest fix:** trace declared entrypoints; produce scope inventory; route legacy through canonical wrapper or quarantine.

### E. Independent verifier — PARTIAL
- **Exists:** standalone verifier; 18/18 fixtures.
- **Missing:** merkle-proof negative, duplicate-issuance, truncation semantic, mutation/adversarial-combination matrix, cryptographic external-anchor verification.
- **Root cause:** incomplete fixture/mutation coverage; no external anchor protocol.
- **Smallest fix:** add fixtures/mutation harness; define signed-checkpoint format or mark external anchor crypto BLOCKED.

### F. Final-commit fresh-clone reproduction — PASS (local 9608c5e)
- Reproduced for 9608c5e. Must rerun for any new final commit.

### G. Prereg provenance — PASS
- Discrepancy documented; frozen file unchanged.

## Classification
- Class 1 (executed): clean-clone reproduction of 9608c5e.
- Class 2 (engineering): A,B,C,D,E gaps.
- Class 3 (env-dependent): cgroups pids/memory controllers, filesystem quotas, network namespaces/firewall isolation, provider-side spend hard limits, independent-machine/external replication.
