# RSIX Campaign Entrypoint Inventory

Status: DRAFT FORENSIC/DESIGN ARTIFACT (read-only inspection; no campaigns run; no code/policy/frozen evidence changed)
Date: 2026-12-25
Author: session (automated inspection)
Repository: /root/la-rsix-2026-12-18/10_working/cain-42-rsi-x
Branch: research/b731b1
Exact source commit inspected: db1ed59be0bcd354fc8a334caa2c382a80d37433
Worktree: dirty only by pre-existing untracked research/b731b1/RSIX_*AUDIT/*MAP/*PLAN files; no tracked modifications.
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## Method
Static read-only inspection of campaign/runner entrypoints and governance modules. No campaigns executed. No subprocesses launched.

## Entrypoint inventory

| Entrypoint | Kind | Calls gateway? | Auth/receipt check | Commit/protocol binding | Replay protection | Failure behavior | Bypass possibility | Evidence generated |
|---|---|---:|---|---|---|---|---|---|
| `governance/governed_runner.py` | Governed runner module | YES (`ExecutionGateway.execute`) | Yes: signed receipt validated by gateway (schema, trusted governor pubkey, signature, expiry, revocation, nonce, action/target/payload hash, permissions) | Partial: payload hash bound; receipt carries policy_hash; commit/protocol hash NOT explicitly bound in receipt schema | Nonce in-memory + revocation file; ledger append | Fail-closed (`AuthorizationError`/deny) | Direct import/call possible but still requires valid receipt object; keys/trust roots are local files; not OS-isolated | Audit ledger JSONL, generation artifacts, governed_run_summary.json |
| `run_campaign2.py` | Campaign script (legacy) | NO | Ineffective: defines `_rsix_guard()` but never calls it. Guard only blocks when `RSIX_REQUIRE_GOVERNANCE=1`. | None | None | Runs by default; would exit only if env gate set and guard invoked | **BYPASS: direct `python run_campaign2.py` executes without receipt/gateway/commit binding** | Campaign2 JSON/CSV/reports/generations under outdir |
| `run_rsix.py` | Campaign script (legacy G0-G5) | NO | Partial/weak: calls `require_governance_context` in `run_all()` but guard blocks only when `RSIX_REQUIRE_GOVERNANCE=1` (default off) | None | None | Runs by default; blocks only with env gate enabled | **BYPASS: default execution without receipt/gateway/commit binding** | Generations/results/reports/evidence files under outdir |
| `research/b731b1/so2/so2.py` | Research script (SO2) | NO | None observed (design artifact; not wired) | None by gateway | None by gateway | Runs as script | **BYPASS if executed** (dev/research path) | SO2 outputs per script |
| `research/b731b1/so2/analyze_so2.py` | Analysis script | NO (analysis only) | None | None | None | Reads/writes analysis outputs | Low-risk (analysis), but not receipt-bound | Analysis outputs |
| Direct Python import/call of evaluator/generator functions | Library path | NO | None | None | None | Executes function | **BYPASS: any process can call internal functions directly** | In-memory / caller-defined |
| `python -m ...` / alternate launcher / shell wrapper | Alternative launcher | NO unless wrapped | None | None | None | Executes | **BYPASS: alternate entrypoint** | Depends |

## Notes
- `run_campaign3.py`, `run_campaign4*.py` not present in this repo commit (they exist in other stage snapshots); this inventory covers this repo’s actual entrypoints.
- The governed path is real but optional; it is not the only executable path.
- `governance/guard.py` is defense-in-depth only (env var gate), explicitly documented as not a complete security boundary.
