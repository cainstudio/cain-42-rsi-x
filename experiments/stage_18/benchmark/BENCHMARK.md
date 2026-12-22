# Stage 18 outsider benchmark

REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Three fresh anonymous runs of the documented command:
- clone the published Stage 18 branch (head `20686cc`), then run `sh cain42-audit/independent_audit/run_audit.sh`;
- each run used an empty HOME, no credentials and no git configuration;
- machine: Ubuntu 26.04.1, Python 3.14.4, git 2.53.0, 6 vCPU Xeon, 15.8 GB.

| Run | Clone | Evidence download | Audit | Clone to report | Peak memory | Result |
|---|---|---|---|---|---|---|
| 1 | 1.66 s | 1.8 s | 27.11 s | 30.78 s | 158 MB | 86 verified · 0 failed · 5 flagged · 0 unavailable · 15/15 |
| 2 | 1.53 s | 1.9 s | 27.08 s | 30.64 s | 158 MB | identical |
| 3 | 1.63 s | 1.8 s | 26.96 s | 30.55 s | 158 MB | identical |

- **Identical results** in all three runs: same checks, same outcomes.
- With `--network`, which compares pins with GitHub's branch heads: **97 verified · 0 failed · 5 flagged · 0 unavailable**. Report (verbatim kit output): `AUDIT_REPORT_network_from_github_20686cc.verbatim.txt`.
- C20 (workflow files on main match the approval manifest; the manifest used equals the published one) and C22 (the running kit equals the published kit) are VERIFIED once the branch is published.
- These timings come from the authoring AI system's own machine; an outsider's will differ, but the check results should not.
- This measures verification, not replication.
