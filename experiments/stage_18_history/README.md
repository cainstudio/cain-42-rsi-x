# Stage 18 run history (kept unedited, failures included)

REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

| File | What happened |
|---|---|
| `hostile_run1_before_hardening.json` | 8/13. Real kit weaknesses H01 (hidden `uname -p` subprocess), H04 (look-alike status letters on main's head), H13 (no self-check); harness bugs in H01, H04/H05/H10 and H09 |
| `hostile_run2_after_hardening.json` | 11/13: H01 (`platform.platform()` also spawns uname) and H04 (exact-match test insufficient when the genuine line also appears) |
| `hostile_run3_after_hardening_2.json` | 13/13 (copied to `hostile/HOSTILE_RESULTS.json`) |

Audit-kit runs for Stage 18 are in `independent_audit/audit_history/` (run 9: FAILED on the HDA-1 ops-ratio tolerance, which was below the published 4-decimal precision; run 10: C12 caught the unregistered new check C21; run 11: hardened kit, 0 failed).
| `hostile_run4_reworded_H05.json` | 13/13 after rewording H05's description (the summary document had quoted the forged status string; verify18 run 1 caught it) |
| `verify18_run1_local_2b2a17f_FAIL_35of37.json` | verify18 FAILED 35/37: (1) HOSTILE_SUITE.md quoted a forged positive status string; reworded. (2) verify18's own pattern for attack names missed A1 (f-string) and A11 (appended directly); pattern fixed, still requires all 11 families |
| `negative_controls18_run1_stale_origin_main_in_clones.json` | 6/6 rejected, but every throwaway clone also failed the scenario check because its origin/main pointed at the local checkout's stale main; controls now copy the real remote refs (`../stage_18/NEGATIVE_CONTROLS18_RESULTS.json`: 6/6 rejected, each only on its intended checks) |
