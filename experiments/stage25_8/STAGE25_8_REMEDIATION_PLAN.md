# STAGE25_8 Remediation Plan

## Ordered shortest technically valid path to fixed exit gate

1. **F (always):** rerun clean-clone reproduction on every final commit after changes. (S)
2. **E:** complete missing verifier fixtures/mutation matrix; mark external-anchor crypto BLOCKED unless a real signed-anchor format is available. (S/M)
3. **D:** bounded runtime trace for declared campaign entrypoints; reconcile/route legacy campaign2/3/4_dev guards through canonical wrapper; publish unresolved paths. (M)
4. **B:** add deterministic barrier race tests (consume/revoke/expire) + DB fault injection; document linearization. (M)
5. **A:** add execution-state lifecycle records + SIGKILL crash-injection harness; prove no double-exec/false-success; mark ambiguous external side effects as reconciliation-required. (M)
6. **C:** implement canonical governed launcher with available OS controls (timeout/RLIMIT_CPU/RLIMIT_AS/RLIMIT_FSIZE/workspace cwd); test overrun via launcher; explicitly mark nproc-cgroup/memory-cgroup/disk-quota/network-egress/provider-spend as PASS or BLOCKED per environment capability. (M/L)

## Environment-dependent (may be BLOCKED)
- cgroup v2 pids/memory delegation
- filesystem quotas / bounded volumes
- network namespace/egress firewall
- provider-side hard spend caps
- independent-machine reproduction / third-party replication

## Scientific transition (parallel, no holdout exposure)
- Prepare G0-G3 prereg candidate (already drafted) but do not freeze/execute until governance gate passes.
- Resolve prereg salt provenance by signed rationale or new prereg hash (do not alter frozen file).

## Stop condition
If C requires unavailable OS controls, report GOVERNANCE_EXIT_GATE: NOT PASS with BLOCKED criteria (not waived). Do not run diagnostic/G0-G3.
