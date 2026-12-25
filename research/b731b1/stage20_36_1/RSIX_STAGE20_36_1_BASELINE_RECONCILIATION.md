# RSIX Stage 20.36.1 Baseline Reconciliation

Status: READ-ONLY FORENSIC/DESIGN (no code changes, no merge/rebase/cherry-pick, no campaigns, no key generation)
Date: 2026-12-25
Author: session (automated inspection)
Repo: /root/la-rsix-2026-12-18/10_working/cain-42-rsi-x
Branch: research/b731b1
HEAD: 7fa2ebea6efaf846e01d2235faa052a9ab660d23
origin/main: e49e58dd679c0f1297c8a4c00f3d167e4bae0f54
Engineering baseline (Stage 20.35/36 line): db1ed59be0bcd354fc8a334caa2c382a80d37433
Merge-base(main,HEAD): 4d443f380f23ded0d206a48cffe9a691cac7385f
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## 1. Exact ancestry / divergence
- `origin/main` = `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` ("Open the post-Scan-5 phase and the remediation register", e49e58d).
- `research/b731b1` HEAD = `7fa2ebea6efaf846e01d2235faa052a9ab660d23`.
- Engineering baseline referenced = `db1ed59be0bcd354fc8a334caa2c382a80d37433` (stage4f12).
- Merge-base(`origin/main`, HEAD) = `4d443f380f23ded0d206a48cffe9a691cac7385f` (4d443f3, "Publish RSI-X G0-G10 evidence package...").
- Divergence: `origin/main...HEAD` = **64 commits on main not in HEAD, 7 commits in HEAD not in main**. The branches **diverged** at 4d443f3; b731b1 is NOT based on main tip.
- Commits on HEAD not in main (7): 1d79e95, 2ee81c0, db1ed59, 3e39cf1, 25e761e, dd12ce2, 7fa2ebe.
- Commits on main not in HEAD: 64 (post-4d443f3 mainline progression to e49e58d).

## 2. Code changes relative to main (HEAD not in main)
Total changed files (origin/main..HEAD): 170+ (includes many experiment/evidence artifacts from b731b1 line and from the 7 local commits). 
Code-bearing changes introduced on b731b1 line but absent from main include: `governance/*` (new), `run_campaign2.py` (modified vs main snapshot), `run_rsix.py` (modified), `tests_governance/*`, `improver/evaluation_engine/evaluator.py` (modified), plus research/evidence artifacts.
The 4 engineering commits on top of db1ed59 changed only: `governance/gateway.py`, `governance/guard.py`, `improver/evaluation_engine/evaluator.py`, `run_campaign2.py`, `run_rsix.py`, tests_governance additions, and research docs (see `git diff --name-only db1ed59..HEAD`).

## 3. Classification (engineering commits dd12ce2/25e761e/7fa2ebe/3e39cf1)
| Change | Classification | Notes |
|---|---|---|
| `governance/guard.py` fail-closed default + receipt helper | Necessary but incomplete | Blocks B-01/B-02/B-03; does not cover all paths; trust-root pinning optional when roots not passed. |
| `run_campaign2.py` guard call | Necessary | Fixes defined-but-never-called guard. |
| `run_rsix.py` guard upgrade | Necessary | Removes env-only allow. |
| `governance/gateway.py` durable nonce | Necessary but incomplete | Local file atomic replace; no distributed lock. |
| `evaluator.evaluate_policy_validated()` | Necessary (M1 metric) | Small additive function; no existing behavior changed. |
| `tests_governance/test_stage20_37_binding.py` | Necessary | 5/5 PASS local. |
| `tests_governance/test_metric_validity.py` | Necessary | 6/6 PASS local. |
| `research/b731b1/stage20_*` docs | Evidence/docs | No runtime effect. |

## 4. Unrelated/historical modifications
- b731b1 line includes 64-commit divergence from main (main moved forward independently). This means b731b1 carries its own historical state and is missing main's 64 commits. Merging blindly risks conflict and evidence confusion.
- No evidence of malicious changes observed; but full security review of 64-divergent main commits vs b731b1 not performed.

## 5. Frozen evidence conflict check
- No frozen evidence files modified by the 4 engineering commits (diff limited to governance/evaluator/scripts/tests/docs).
- `tests_governance/adversarial_test_report.json` is MODIFIED UNSTAGED (2 lines changed: timestamp/count context from local run). This is a dirty-worktree artifact, not an intentional frozen-evidence update; must be reconciled before any merge.
- Untracked `tests_governance/tmp_stage20_37/` contains local temp test state (`ledger.jsonl`, `used_nonces.json`) — must not be committed.

## 6. Safest integration path (recommendation, no action taken)
**Safest:** fresh implementation branch from `origin/main` (e49e58d), then cherry-pick/reimplement only the minimal necessary enforcement changes after confirming main's current structure. Reason: 64-commit divergence makes rebase/merge risky and noisy; main may already contain conflicting governance/evidence changes. 
**Alternative:** cherry-pick specific commits onto a main-based branch after review. 
**Not recommended:** merging b731b1 wholesale into main.
No merge/rebase/cherry-pick/reset performed.

## 7. Dirty worktree (reported separately)
- Unstaged modified: `tests_governance/adversarial_test_report.json` (2 insertions, 2 deletions; local test-run side effect).
- Untracked: `tests_governance/tmp_stage20_37/` (tmp test artifacts: ledger.jsonl, used_nonces.json). Should be cleaned/ignored, but not removed by this session.
