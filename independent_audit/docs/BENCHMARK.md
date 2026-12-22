# Benchmark: the three-minute target

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**

**Target:** at most 180 s for `python3 independent_audit.py --all` on pre-downloaded evidence.

**Measured result: met.** Three consecutive runs took **25.99 s, 25.95 s and 26.14 s** wall clock (GNU time), each including all 73 checks and all 15 negative controls. A cold start with `run_audit.sh` (anonymous download included) took 27.8 s. Peak resident memory was about 160 MB.

| Item | Value |
|---|---|
| CPU | Intel Xeon Processor (Skylake, IBRS), 6 vCPUs (the kit is single-threaded) |
| RAM | 15840620 kB |
| OS | Ubuntu 26.04.1 LTS, Linux-7.0.0-44-generic-x86_64-with-glibc2.43 |
| Python | 3.14.4 (CPython), run with `-I -B` (isolated, no bytecode) |
| git | git version 2.53.0 |
| Third-party packages | none |
| Evidence on disk | 10,725,596 bytes (two no-checkout clones; downloaded in about 1.3 s; **download time not included**) |
| Network during the timed run | none (`--network` adds roughly 1–2 s of `git ls-remote`) |
| Work done per run | 4,692 git objects re-hashed; 4623 manifest files (48,059,687 bytes) SHA-256-checked; 384 + 96 raw lineage rows, 1,795 ledger events, 1,792 checkpoints, 370 HDA raw rows recomputed; 15 attacks |

**Scope of the three minutes.** The time covers integrity, provenance and the lightweight recomputations listed in `AUDITOR_README.md`. It does **not** cover reconstructing any experiment (L3), rerunning one (L4: Stage 13 used about 3.0 million oracle runs; the Stage 15 proposal about 56.8 million), or replication (L5). Those take hours to weeks of compute and human work.

A post-publication timing from a fresh anonymous clone is recorded outside the published commit (see the Stage 17 report).

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**
