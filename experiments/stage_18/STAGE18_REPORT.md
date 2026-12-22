# CAIN-42 Stage 18: Independent reproducibility and scientific remediation

REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Branch `campaign-governed-rsi-stage18-independent-reproducibility-2026-12-22`, started from the verified Stage 17 head `dd2822c`.

- Main, the historical branches, the HDA repository and the mission repository were **not modified**.
- Everything here was produced by the same AI system that produced the evidence being audited.
- NO AUTHORIZATION → NO EXECUTION. NO INDEPENDENT EVIDENCE → NO INDEPENDENT CLAIM. NO REPRODUCTION → NO REPLICATION CLAIM.

## A. Baseline

Recorded before any change (`baseline/`).
- Remote heads: main `6c00de5`, Stage 17 `dd2822c`, diagnosis `a014527`, HDA `192fc50`, mission `a36493c`.
- Verifiers: verify17 44/44, verify16 43/43, rev5 39/40 (the known stale main pin), diagnosis 13/13, offline verifier 65/0.
- Kit: 78 verified, 0 failed, 5 flagged; 15/15 negative controls.

## B. Remediation of the five Stage 17 flags (`remediation/REMEDIATION_REGISTER.md`)

| Flag | Outcome |
|---|---|
| F1 RSI-SO-1 label | Re-applied the preregistered rule with standalone code and with the kit. 3/5 conditions met; primary effect +0.020 (CI −0.025 to +0.065) is below the SESOI of 0.04. "PARTIAL" is not defined by the rule. **Disposition: NOT SUPPORTED.** Rule unchanged; original label preserved. The Stage 17 kit evaluated only 4 of the 5 conditions; corrected. |
| F2 HDA reproducibility | VERIFY.py 5/5 from two fresh clones. A frozen-seed replay (portability patch applied to a temporary copy, no network, no re-freezing) regenerated **160/160 published rows identically, twice** (78 s each). Running the published script directly would have started a *new* study (new beacon, overwritten prereg, timestamp-service contact), so it was not run. A patch proposal for the HDA repository is prepared, but **not applied**: it needs the owner's authorization. |
| F3 wording | 158 occurrences classified: 147 accurate, 8 need a qualifier, 2 unverifiable (HDA "external verification"), 1 inaccurate (mission README "reproducible" while its commands are server-only). **No public text changed** (authorization needed). |
| F4 Stage 13 manifest | Supplemental correction record with the file's hash at each of the three commits. Original preserved. Kit C03 now VERIFIES the record and FAILS any unrecorded change. |
| F5 L1 claims | Raw-data recalculation (kit C21) succeeded for HDA1-CONF, S12-SO, RSIX-SOLVER, RSIX-SO and RSIX-COMPOUND, which are now **L2**. S14-A5, RSIX-LINEAGE, RSIX-TRANSFER, RSIX-INVENTION and S15-PROP stay L1, with reasons. |
| F6 (new) | RSI-X `g5_vs_g0.json` states p = 0.0 with 5 seeds; the exact minimum is 1/32. The whole G0→G5 gain happens at G1, and G2–G9 are per-seed identical to G1. FLAGGED. |

Other findings surfaced by the recalculations, all disclosed in the claim registry:
- HDA-1's "ops_ratio" uses `eval_ops_total`, while the prereg says full-ledger. With `full_ops` it is about 1.87, still ≤ 3.0.
- The campaign-2 preregistration was first committed together with its results.

## C. Workflow approval: one manifest

- `independent_audit/registry/workflow_approvals.json` replaces the three typed-in pins.
- It is an append-only, hash-chained list, anchored to the Stage 17 pin read from git history.
- Three separately written validators read it: the kit (C20), the diagnosis check v2 and verify18. None embeds the hash; verify18 searches their source to confirm this.
- **18/18 adversarial scenarios** come out as expected under all three validators.
- It is labelled **project-controlled governance, not independent approval.**

## D. Claims (`claims/EVIDENCE_MATRIX.md`)

17 claims on the scale L0–L4: **12 L2, 5 L1, 0 L3, 0 L4.**

## E. Auditor hardening (`hostile/HOSTILE_SUITE.md`)

13 hostile tests, run separately. The historical 15 negative controls are unchanged.

| Run | Result | Notes |
|---|---|---|
| 1 | 8/13 | Three real weaknesses, plus three harness bugs |
| 2 | 11/13 | |
| 3 | **13/13** | |

Weaknesses fixed:
- a hidden `uname` subprocess;
- look-alike status letters on main's head not detected;
- no self-check;
- inherited `GIT_*` environment variables, now sanitized.

## F. Outsider experience

Commands are in `reproduction_protocol/INDEPENDENT_REPRODUCTION_PROTOCOL.md`; the benchmark is in `benchmark/BENCHMARK.md`.
- Three fresh anonymous runs from GitHub gave identical results: 86 verified, 0 failed, 5 flagged, 0 unavailable, 15/15.
- Each took about 30.6 s from clone to report, with about 160 MB peak memory.
- With `--network`: 97 verified, 0 failed, 5 flagged, 0 unavailable.
- The replay takes about 80 s on 4 cores.

## G. Review and gates

- **NO INDEPENDENT REVIEWER RECRUITED. NO INDEPENDENT EXTERNAL REPLICATION COMPLETED.**
- The review package is ready; the registers are empty and nobody was contacted.
- Gates: see `STAGE18_GATES.md`. Gates needing an outside party or authorization are BLOCKED or OPEN, so **Stage 18 does not advance any claim beyond L2.**

## H. Status, separated

**VERIFIED FACTS** (checkable by anyone with the commands above):
- Evidence integrity in the pinned scope.
- The 12 L2 recalculations.
- RSI-SO-1 does not meet its preregistered SUPPORTED rule.
- The 160 RSI-SO-1 rows follow from the published code and frozen seeds.
- The workflow on main matches the approval manifest.

**IMPLEMENTATION CLAIMS** (true of this software as tested, not proven in general):
- The kit imports and runs no CAIN code.
- It resists the 15 + 13 attacks tested.
- The three validators agree on 18 scenarios.

**UNRESOLVED HYPOTHESES:**
- Whether any RSI mechanism in CAIN-42 works beyond these internal, organisation-authored benchmarks.
- Second-order RSI (NOT SUPPORTED).
- Everything requiring an independent party (L3, L4).

## Authorization requested (nothing done without it)

1. Main: point the README/investor verify block and the badge workflow at the Stage 18 kit. Changing the workflow file needs a new manifest entry, by design.
2. Main and other repositories: apply the F3 wording corrections and the F6 note.
3. HDA repository: add `REPRODUCE_PORTABLE.sh`, the replay tool and the errata; annotate the RSI-SO-1 label.
