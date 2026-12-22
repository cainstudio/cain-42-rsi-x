# Stage 18 run history (kept unedited, failures included)

REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

| File | What happened |
|---|---|
| `hostile_run1_before_hardening.json` | 8/13. Real kit weaknesses H01 (hidden `uname -p` subprocess), H04 (look-alike status letters on main's head), H13 (no self-check); harness bugs in H01, H04/H05/H10 and H09 |
| `hostile_run2_after_hardening.json` | 11/13: H01 (`platform.platform()` also spawns uname) and H04 (exact-match test insufficient when the genuine line also appears) |
| `hostile_run3_after_hardening_2.json` | 13/13 (copied to `hostile/HOSTILE_RESULTS.json`) |

Audit-kit runs for Stage 18 are in `independent_audit/audit_history/` (run 9: FAILED on the HDA-1 ops-ratio tolerance, which was below the published 4-decimal precision; run 10: C12 caught the unregistered new check C21; run 11: hardened kit, 0 failed).
