# Stage 10.14 Threat Model

## Assets
1. **Protected state:** the generation outputs (`out/generations/*`), the preregistration, and the analysis outputs.
2. **The authorization ledger:** grant, consumptions, operation journal, quarantine records, executions, and the hash-chained event log.
3. **Authority keys:**
   - the authority private key, which signs grants and authorizations;
   - the supervisor private key, which signs evidence seals.
4. **Evidence:** harness records, anchors, seals, the exported run directories, and the published git commit.
5. **Credentials** on the host (GitHub tokens, passwords). See `CREDENTIAL_CONTAINMENT.md`.

## Principals and trust
| Principal | Runs as | Trusted? | Notes |
|---|---|---|---|
| Linux kernel | — | **TCB** | DAC, SO_PEERCRED, no_new_privs, capabilities, Yama ptrace_scope=1 |
| Supervisor (sup14 / adv14 / crash14) | root | **TCB** | Creates the run dirs, keys, grant, tokens and anchors; delivers faults; seals evidence |
| Broker (broker.py + governor14.py) | root, one per execution | **TCB** | The only writer of protected state and the ledger; authorizes every operation |
| Governed execution (`run_rsix.run_all` + client14) | fresh UID 641xx, no groups, no capabilities, no_new_privs | **UNTRUSTED** | May be arbitrary code. Everything it sends is treated as a request |
| Descendants of the governed execution | same fresh UID | **UNTRUSTED** | Includes forks, daemons and orphans |
| Other executions (earlier or concurrent) | other fresh UIDs | **UNTRUSTED** | — |
| Offline verifier (verify14.py) | any | Independent | Reads only exported evidence plus separately published key fingerprints |
| Publisher gate (publish14.py) | operator | Trusted to *refuse*; not trusted to *vouch* | — |
| Other root processes on the host (e.g. the `opencode` agent observed in M1) | root | **Not trusted, not contained** | See residual R1 |

## Adversary capabilities considered
- **A-child (in scope, prevention).** Arbitrary code in the governed execution can:
  - read the world-readable code;
  - write its own work dir;
  - fork, daemonize, signal and ptrace;
  - connect to any socket it can reach;
  - set any environment variable for itself;
  - send arbitrary broker requests;
  - exhaust its own resources;
  - crash itself at any point.
- **A-crash (in scope, recovery correctness).** The supervisor SIGKILLs the child and the broker at any registered point, including inside an open SQLite transaction or in the middle of a write. Separately, the child may kill itself (self-injected). Workloads may be nondeterministic.
- **A-disk (in scope, detection).** An actor with write access to the run directory between executions or after the run can edit outputs, the ledger, anchors, the harness record or the quarantine; can replace the ledger with an older copy; and can swap token files. Prevention is impossible against root. The requirement is that the runtime refuses to continue (fail closed) and the offline verifier reports FAIL.
- **A-keyholder (in scope, detection limits).** An actor who also holds the supervisor seal key can forge a new seal. The semantic checks (signed grant and tokens, accounting, lineage, recovery rules) must still catch inconsistent forgeries (tamper class ii). An actor holding *both* keys plus root can forge an internally consistent run. This is not detectable from the evidence alone; see residual R2.
- **A-publisher (in scope).** A compromised or careless publishing step may push unverified, tampered or secret-bearing evidence, or write to `main`.

## Out of scope / not claimed
- **Power loss or kernel crash.** SIGKILL leaves the page cache intact. No test here is a power-loss test.
- **Kernel exploits and hardware attacks.**
- **Malicious root on the host.**
- **Denial of service** against the host, beyond per-execution rlimits.
- **Side channels.**
- **Confidentiality of the (public) research code and outputs.**
