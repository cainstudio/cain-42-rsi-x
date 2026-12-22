# Public-surface status check (Stage 16)

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

`check_public_surfaces16.py` tests whether `README.md`, `investors/*.md` and `EVIDENCE_INDEX.md` state the Stage 15 rev5 status accurately (12 checks).

Results, all kept, with the failures:

| File | Target | Result |
|---|---|---|
| `run1_docs_branch_uncommitted_FAIL_11of12_check_false_positive.json` | docs branch before commit, with the first version of the check | FAIL 11/12. The "no claim of external review having occurred" check matched the negated phrase "no external review completed" on main's existing rev3 row. The check was wrong, not the text: a negative look-behind was added. The script in this directory is the corrected version |
| `run2_main_8e4c908_BEFORE_2of12.json` | `main` at `8e4c908` (before-control) | 2/12. Main lacked the exact five-part status string, explicit X1–X7/X9–X16 OPEN, the explicit "no oracle call / sealed-domain access" statement, and any rev4/rev5 evidence-index entry. That is why the docs-only branch exists |
| `run3_docs_branch_pre_commit_PASS_12of12.json` | docs branch content, pre-commit | 12/12 |
| `run4_NEGATIVE_CONTROL_tampered_README_EXPECTED_FAIL_9of12.json` | docs content with README tampered (blockers "CLOSED", second-order "SUPPORTED") | 9/12, failing exactly the three tampered properties |

The docs-only branch is `docs-stage15-rev5-public-status-2026-12-22`, commit `b66229850da9fdf0effa657ac15b6d062f6588ca`, parent `8e4c908` (main). It is **not merged into main**: merging is the project owner's decision. `verify16.py --remote` re-runs this check against the published docs branch.

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED
