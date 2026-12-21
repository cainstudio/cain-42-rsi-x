# Stage 10.14 Limitations

1. **Not replicated.** Every result was produced by one agent on one host. Independent replication status: **NOT REPLICATED** (see `repro/REPRODUCE.md`).
2. **SIGKILL is not power loss.** Supervisor-delivered SIGKILL, including inside open SQLite transactions, leaves the kernel page cache intact. The ledger uses `synchronous=FULL` with a rollback journal and atomic `os.replace` with directory fsync, but **no power-loss, kernel-crash or storage-fault test was performed.**
3. **Root is the trusted computing base.** The supervisor, broker and authority all run as root. Root processes on the host are not contained:
   - residual **R1**: an untrusted `opencode` agent running as root was observed;
   - residual **R2**: holding both private keys plus root allows an internally consistent forgery.

   The authenticity of host-produced evidence therefore rests on the host's root not having interfered. The evidence itself cannot prove that.
4. **Keys are per run and live on the same host as the runs.** There is no HSM, no external transparency log and no timestamping authority. The published key fingerprints are anchored only by the git commit on GitHub.
5. **Detection, not prevention, against disk and root attackers.** Ledger edits, rollback and evidence tampering are refused at the next execution and flagged by the offline verifier. They cannot be prevented by an unprivileged design.
6. **Nondeterminism handling is conservative.** Any interrupted pinned operation whose recomputation differs is quarantined and needs a new, budget-consuming authorization. Interrupted batches are never resumed. This is safe but costs budget. The real workload has one known nondeterministic field: `reports/summary.json:generated_at`, which is wall-clock and written by the analysis batch.
7. **Test hooks exist in the governed code path:**
   - `RSIX_TEST_NONDETERMINISTIC_SLOT` (adds a random file to one generation);
   - `RSIX_TEST_CHILD_SELFKILL_AFTER_COMMIT` (child-side self-kill).

   They are child-side and confer no authority. A malicious child could do the same without them. They are documented in the trust-boundary inventory (TB07).
8. **No disk quota** on broker-mediated writes (G-2). A single request is capped at 64 MiB, and the total is bounded only by the 8–9 authorized operations.
9. **Linux-specific.** The design relies on `SO_PEERCRED`, `/proc` starttime, `setpriv` and Yama ptrace_scope. It is not portable as is.
10. **Scope of the research workload.** `run_rsix.py` is a small synthetic RSI-X experiment. This stage hardens the governance around it. It makes **no** claim about capability, recursive self-improvement or general intelligence:
    - second-order RSI: **not established**;
    - AGI: **NOT ESTABLISHED**.
11. **Credentials are not secure yet** (`docs/CREDENTIAL_CONTAINMENT.md`). Token revocation, password rotation and fine-grained token setup are pending user action. Until then every listed credential is treated as compromised.
12. **Stage 10.13 in-process mode** (`RSIX_GOVERNOR=1`) is still present so that the 10.13 evidence stays reproducible. It is a same-UID design and **is not an evidence path for 10.14.** The 10.14 verifier rejects any execution that is not `mode=broker`.
13. **Pre-existing regression failure.** `campaign4f6/test_real_runner_block.py` fails 6/8, identically before and after Stage 10.13 and 10.14 changes (it was not introduced here). It is reported, not fixed.
