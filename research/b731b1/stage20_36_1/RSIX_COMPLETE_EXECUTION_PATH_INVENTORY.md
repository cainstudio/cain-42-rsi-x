# RSIX Complete Execution Path Inventory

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

## Method
Static grep/inspection (read-only). No execution. Searched for `__main__`, `def main/run_`, subprocess/os.system/os.exec, dynamic execution surfaces.

## Entry points / execution-capable files (b731b1 HEAD)

| Path | Kind | Execution capability | Classification |
|---|---|---|---|
| `run_campaign2.py` | CLI script (`__main__` -> main) | Runs campaign2 generation loop, evaluates, writes artifacts | **PROTECTED BUT INCOMPLETELY VERIFIED** (guard added; default deny; receipt helper exists but full v2 commit/manifest/trust-root binding not mandatory end-to-end; direct import of functions still possible) |
| `run_rsix.py` | CLI script (`__main__`, argparse `run`) | Runs G0-G5 run_all loop | **PROTECTED BUT INCOMPLETELY VERIFIED** (same) |
| `governance/governed_runner.py` | Library + importable module (`__main__` not primary; has run_governed_campaign/run_governed_generation) | Executes governed generation via gateway | **PROTECTED BUT INCOMPLETELY VERIFIED** (gateway checks signature/payload/expiry/nonce/revocation/action/target; no commit/protocol/manifest binding in receipt schema v1; library callable) |
| `research/b731b1/so2/so2.py` | Research script (`__main__`) | Runs SO2 study episodes | **UNPROTECTED** (no guard/gateway/receipt) |
| `research/b731b1/so2/analyze_so2.py` | Analysis script | Reads/writes analysis; no campaign execution | **NOT APPLICABLE** (analysis) / **UNPROTECTED** as process |
| `experiments/baseline_snapshot/code/run_rsix.py` | Snapshot copy (`__main__`) | Historical snapshot runnable script | **UNPROTECTED** (snapshot; should not be execution path but is runnable) |
| `verification/offline_verifier.py` | Verification CLI | Verifies evidence; no campaign | **NOT APPLICABLE** |
| `verification/governance/independent_governance_verifier.py` | Verification CLI | Verifies governance ledger/receipts | **NOT APPLICABLE** |
| `verification/tamper_tests/tamper_test.py` | Test script | Tamper test | **NOT APPLICABLE** |
| `scripts/generate_status.py` | Utility script | Generates status | **NOT APPLICABLE** |
| `governance/verifier.py` | Library/CLI potential | Verification | **NOT APPLICABLE** |
| `tests_governance/*.py` | Tests | Test execution | **NOT APPLICABLE** (test-only) |

## Named in directive but not present on this branch
- `campaign.py`, `recursion_arms.py`, `operators.py`, `manager.py`, `decide.py` — **NOT FOUND** on b731b1 HEAD. (May exist on main or other branches; OPEN/UNKNOWN for other branches.)
- `campaign3/campaign4` runners — **NOT FOUND** on b731b1 HEAD.

## Indirect/library execution paths (bypass-capable)
| Path | Risk |
|---|---|
| Direct import + call of `run_generation()` / `run_all()` / `run_governed_generation()` | Bypasses script guard unless guard inside function (run_all has guard; run_generation no). |
| Direct import + call of `evaluate_policy()` / `evaluate_policy_validated()` / `evaluate_mechanism()` | No governance; compute-only but can be used to run experiments. |
| `subprocess` in invention engine (`improver/invention_engine/invent.py`, baseline snapshot copy) | Execution surface; not campaign authorization boundary. |
| Any new Python script loading improver modules | UNPROTECTED by default. |

## Graph (text)
- CLI user -> `run_campaign2.py` -> guard (deny by default) -> `main()` -> `run_generation()` (no internal guard) -> evaluator/generator/invent.
- CLI user -> `run_rsix.py run` -> argparse -> `run_all()` -> guard -> generation loop.
- CLI/library -> `governance/governed_runner.run_governed_campaign()` -> governor+gateway per action (partial binding).
- CLI user -> `research/b731b1/so2/so2.py` -> direct experiment execution (NO GUARD).
- Any Python process -> import improver.* / governance.* functions directly (NO GUARD at library boundary).

## UNKNOWN
- main-branch-only entrypoints (not inspected on main code tree beyond worktree creation).
- Any runtime-generated scripts/workers outside repo.
