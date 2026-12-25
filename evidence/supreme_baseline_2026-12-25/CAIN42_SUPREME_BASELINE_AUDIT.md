# CAIN-42 Supreme Baseline Audit

**Status:** READ-ONLY BASELINE INSPECTION (no code changes, no execution, no publication)  
**Date:** 2026-12-25  
**Auditor/workspace:** OpenCode agent session (local filesystem inspection only)  
**Authorization scope used:** read-only repository inspection, evidence inventory, architecture analysis, isolated planning artifacts (per directive section 15).

## 1. Canonical baseline identity (verified)

| Item | Value | Verification |
|---|---|---|
| Canonical repo (named) | `github.com/cainstudio/cain-42-rsi-x` | User directive; local clones have origin `https://github.com/cainstudio/cain-42-rsi-x.git` |
| Baseline main commit (named) | `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` | Present locally; `git cat-file -t` = commit. Matches local clone `/root/cain42_audit3/cain-42-rsi-x` HEAD on branch `audit/fourth-grokbot-scan`. |
| Baseline main commit (observed origin/main) | `e81a2d2f53867fc1fff9a39672ea4ac438a16022` | `origin/main` in `/root/cain-42-rsi-x-4f4` is 2 commits ahead of e49e58dd (both are front-page/evidence commits). |
| Stage 20.36 commit (named) | `cf4a0939f42989f3794db5679469b085311b6363` | `git rev-parse --verify` resolves in local clones, but `git cat-file -t` reports object missing/not readable locally. **Not independently inspectable in this workspace.** |
| Stage 20.36 branch (named) | `stage20.36-mechanical-governance-enforcement` | **Not found** as a local/remote branch name in inspected clones. Nearest observed remote: `origin/research/stage20-36-2-complete-authorization` (points to `f5ddf51eb24c91a1a0ebb466030f5091d89c88df`, different commit). |
| Stage 20.36 tree (named) | `b7455525cc90cb5681ba0fffa8b07717a0ab1579` | **Not verified** (commit object unavailable locally). |

**Baseline integrity note:** The named Stage 20.36 implementation cannot be treated as an established baseline in this workspace because its commit object is not readable locally and the named branch is absent. Per directive, it remains a candidate baseline, not independently established fact.

## 2. Repositories / worktrees inspected (read-only)

| Local path | HEAD | Branch | Dirty? | Notes |
|---|---|---|---|---|
| `/root/cain42_audit3/cain-42-rsi-x` | `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` | `audit/fourth-grokbot-scan` | no tracked changes observed | Clean baseline at named main audit commit. |
| `/root/cain-42-rsi-x-4f4` | `1057006f4bf1237e9fd7ea38a3d9f41a52fc9763` | `stage19-full-rsi-closure-2026-12-22` | `?? experiments/campaign4f10/` (untracked) | Later working tree; contains `governance/`, `integrations/`, `tests/`, campaign3/4 scripts. Most complete local RSI-X clone. |
| `/root/cain42_fixes/cain-42-rsi-x` | `9f8728c7a076229cf4f0dce92a6c9304d4ab9934` | `stage25.50-public-release-readiness` | not fully inspected | Different stage line. |
| `/root/cain42_evidence/` | n/a | n/a | n/a | Contains CERTIFICATION.json/md and Scan 10/11 pasted artifacts. |

## 3. Baseline (e49e58dd) actual implementation

### 3.1 Top-level structure (observed)
- Core scripts: `run_rsix.py`, `run_campaign2.py`, `quick_verify.sh`, `scripts/generate_status.py`.
- Packages/code: `improver/` (adaptive_selection, candidate_generation, evaluation_engine, invention_engine, self_modification).
- Evidence/data: `experiments/`, `generations/`, `inventions/`, `results/`, `reports/`, `second_scan_evidence/`, `verification/`.
- Docs: `README.md`, `ARCHITECTURE.md`, `CURRENT_STATUS.md`, `LIMITATIONS.md`, `REMAINING_BLOCKERS.md`, `REPRODUCIBILITY.md`, `EXTERNAL_REPLICATION_PACKAGE.md`, status JSONs, scan readmes.

### 3.2 Executable entrypoints (e49e58dd)
| Entrypoint | Present | Purpose (observed) | Governance boundary |
|---|---:|---|---|
| `run_rsix.py` | yes | Runs G0-G5 generation loop, evaluation, manifests, stats, tamper/checksum outputs. | **None observed.** No authorization, no receipt, no MCPGate, no ClawX. Direct local execution. |
| `run_campaign2.py` | yes | Runs post-G5 G6-G10 campaign + stronger second-order/transfer experiments. | **None observed.** Same as above. |
| `scripts/generate_status.py` | yes | Status generation utility. | No execution boundary; utility script. |
| `quick_verify.sh` | yes | Offline verification helper. | Verification/read-only intent. |
| `scripts/campaign_runner.py` | **no** | Named in directive as priority. | **Absent at baseline.** |
| `verification/offline_verifier.py` | present in tree (verification dir) | Offline verification. | Read-only verifier. |

### 3.3 Direct import/callable execution paths (e49e58dd)
- `run_rsix.py` imports `improver.evaluation_engine.evaluator`, `improver.candidate_generation.generator`, `improver.invention_engine.invent`, `improver.adaptive_selection.selector`, `improver.self_modification.self_modify` and executes generation/adoption logic directly in-process.
- `run_campaign2.py` imports same improver modules and directly runs generations/adoption/experiments.
- No gateway import/guard observed in either runner.
- No subprocess worker isolation observed in either runner.
- No cryptographic approval/receipt verification observed in either runner.

### 3.4 Authorization / receipt / evidence-boundary components (e49e58dd)
| Component | Present at e49e58dd | Evidence |
|---|---:|---|
| `governance/` package | **No** | `ls governance` missing. |
| MCPGate enforcement | **No** | No MCPGate code in repo; only mentions in docs/status. |
| ClawX evidence preservation integration | **No** | No ClawX code in repo. |
| Execution receipts / signature verification | **No** | No receipt/signing modules. |
| Append-only ledger/checkpoint anchor | **No** | No ledger/checkpoint modules. |
| Trust store / key management | **No** | No trust store module. |
| Worker launcher / runner guard / operation guard | **No** | No such modules. |

## 4. Later local working-tree state observed (4f4, 1057006, NOT baseline)

The `cain-42-rsi-x-4f4` worktree (HEAD `1057006f4b...`, branch `stage19-full-rsi-closure-2026-12-22`, dirty with untracked `experiments/campaign4f10/`) contains governance code not present at e49e58dd. This is **observed code**, but it is **not** the named 20.36 baseline and **not** the e49e58dd baseline; it has not been independently audited in this session.

### 4.1 Governance modules present (4f4 worktree)
- `governance/gateway.py` - `ExecutionGateway.authorize/authorize_file`, default-deny; requires trust store, ledger, checkpoint anchor; verifies receipt scope/expiry/revocation/policy; consumes receipt; binds `execution_id` and `ledger_id`.
- `governance/signing.py` - Ed25519 signing/verification via OpenSSL CLI (`openssl pkeyutl`); trust store with key roles (`receipt`,`checkpoint`), statuses (`ACTIVE`,`RETIRED`,`REVOKED`), operation scoping, principal binding, expiry; rejects private key / trust store inside repo.
- `governance/receipt.py` - canonical JSON hashing, proposal/receipt construction, required-field validation, policy binding, payload hash, expiry, revocation list check, execution/ledger identity binding, historical-vs-current verification; rejects unsupported version/algorithm and HMAC-era receipts (`Ed25519` + version 2 required).
- `governance/ledger.py` - SQLite+JSONL hash-chained ledger, append-only event log, Merkle helpers, cross-process lock, `fsync`, ledger identity, issuance/consumption/revocation, replay/duplicate detection, truncation/divergence checks vs checkpoint anchor, resync.
- `governance/checkpoint.py` - checkpoint authority/anchor (socket-based model present), signed checkpoint verification.
- `governance/execution_state.py` - execution state table/transitions/recovery classification.
- `governance/launcher.py` - subprocess launcher with preexec resource limits (CPU/mem/fsize/nproc).
- `governance/runner_guard.py` / `operation_guard.py` - guard entrypoints.
- `governance/governed_run.py` - governed run entrypoint.
- `governance/auth_context.py` - auth context.
- `governance/recovery.py` - recovery logic.
- `governance/legacy_hmac.py` - historical HMAC handling (compatibility/audit path).

### 4.2 Tests present (4f4 worktree)
- `tests/governance/test_governance_lifecycle.py`
- `tests/governance/test_adversarial_bypass.py`
- `tests/governance/test_remediation.py`
- `tests/independent_eval/*` (suite/scenarios/unprivileged)
- `tests/stage25_36/test_paired_analysis.py`

**Not executed in this session (no execution authorization requested; test execution would be an action beyond read-only inspection in this context and was not run).**

### 4.3 Runners/entrypoints in 4f4 worktree (observed names)
- `run_rsix.py`, `run_campaign2.py`, `run_campaign3.py`, `run_campaign4_dev_pilot.py`
- `scripts/generate_status.py`, `scripts/verify_campaign3.py`, `scripts/verify_claim_registry.py`, `scripts/verify_ecosystem_index.py`
- No `scripts/campaign_runner.py` observed.

## 5. Discrepancies (documentation/expectation vs observed)

1. **Stage 20.36 baseline not locally inspectable:** named commit object missing locally; named branch absent. Cannot confirm reported tree/implementation.
2. **`scripts/campaign_runner.py` absent** at e49e58dd and in 4f4 worktree.
3. **Governance gap at named baseline:** e49e58dd (public evidence baseline) contains RSI harness code but no authorization/receipt/MCPGate/ClawX enforcement code.
4. **Governance code exists in later 4f4 worktree but is not the named baseline:** creates branch/commit ambiguity for any claim about "current" governance enforcement.
5. **4f4 worktree is dirty/untracked path present** (`experiments/campaign4f10/`), so worktree state is not clean.
6. **Directive-listed Stage 20.33 multi-lineage modules** (`campaign.py`, `recursion_arms.py`, `operators.py`, `manager.py`, `decide.py`) were not found at e49e58dd; not confirmed in 4f4 scanned paths (not exhaustively searched across all remote branches).
7. **MCPGate/ClawX named in architecture** but no MCPGate/ClawX implementation code observed in inspected RSI-X repo copies; they may be external/private components (not verified here).
8. **Public repo vs "governed execution" narrative:** public baseline demonstrates experimental RSI harness artifacts, not a fully separated cryptographic multi-party production trust architecture.

## 6. Trust assumptions visible from observed code/docs

- 4f4 governance code assumes: OpenSSL CLI available; trust store file outside repo with safe permissions/ownership; ledger DB/log outside repo path as used; checkpoint anchor socket/process available; emergency stop and revocation list paths exist and are readable; local filesystem and OS user/process isolation semantics hold.
- `TrustStore.load` requires non-repo path, regular file, not group/other writable, uid root or current euid - but this is local policy, not independent third-party control.
- Revocation list missing/corrupt => fail closed (good). Emergency stop file existence => deny.
- Gateway requires trust store + ledger + checkpoint anchor; consume requires `execution_id`.
- Ledger verifies chain and checkpoint divergence/truncation; but anchor authority is a local trust component unless independently operated.
- No evidence in inspected public baseline of independently held approver keys, separate-host witness, off-host immutable checkpoints, or multi-party approval in operation.
- Same-host administrator/root compromise can defeat local file/socket/process assumptions (acknowledged by code trust boundary, not solved by it).

## 7. Historical results that must remain immutable (observed)

- G0-G10 generation artifacts, sealed results, stats, manifests, checksums, and prior experiment records under `generations/`, `results/`, `experiments/`.
- Negative/inconclusive second-order result: delta +0.00525, 95% CI [-0.02055, +0.03087], one-sided p=0.332 (CURRENT_STATUS / campaign2 evidence). Must remain visible.
- Negative governed pilot / plateau/ablation/tamper evidence as recorded.
- Scan evidence/readmes and remediation register.
- Existing audit evidence (including Scan 10 certification facts in AGENTS/CERTIFICATION files) must not be rewritten.

## 8. Security / claim posture (baseline)

- **AGI:** NOT ESTABLISHED (repo docs + evidence scope).
- **RSI:** EXPERIMENTAL.
- **Full RSI-X loop:** NOT ESTABLISHED.
- **Independent external replications:** 0.
- **Level E / governance maturity:** cannot be claimed as established from this baseline audit. e49e58dd has no enforcement code; 4f4 has code but no executed independent audit evidence in this session.
- **Scan 10 certification facts (AGENTS):** reproducibility/evidence integrity certified by Grokbot (6th audit in a row, 2026-12-24) for audited commits; C3 library security and Overall NOT CERTIFIED. This audit does not alter or re-adjudicate that.

## 9. What this audit did NOT do

- Did not execute tests or experiments.
- Did not inspect Stage 20.36 commit object (unavailable locally).
- Did not inspect private/protected engine repos (`cain/ksr81r`, `cain/meta_v3`, `cain/rsi42`, Superorganism bundles).
- Did not review CI secrets, deployment infra, key custody, or external witnesses.
- Did not perform dynamic bypass testing.
- Did not publish or modify any repo.

## 10. Baseline conclusion

**Baseline assessment:** the named public baseline (`e49e58dd`) is an evidence-rich but governance-minimal experimental RSI harness repo (no cryptographic execution authorization boundary in code). A later local worktree (`4f4`, 1057006) contains substantial governance primitives (Ed25519 receipts, trust store, hash-chained ledger, checkpoint anchor, execution-state/recovery/launcher guards), but this is not the named 20.36 candidate, is dirty, and was not executed/audited here. The Stage 20.36 candidate named by the directive is **not verifiable in this workspace** due missing local commit object / absent named branch.

**Overall readiness for the mission's end-state claims:** NOT READY.
