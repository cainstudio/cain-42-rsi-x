# Stage 20.31 checkpoint reconciliation, file by file

Checkpoint `d021ae5093d4d2aaa34885798abf5e8d5661ae46`, base `4bdea264adc3bfad0a2e7b965a0b6d9e672cc1a1`. It was not merged. Each of its 31 changed files was compared with the published Stage 20.26, 20.28 and 20.30 code and with this branch. The [bundle](stage20.24-checkpoint/README.md) is unchanged: SHA-256 `e6f7f69eee318a74f8f86cb71fdd443f56c248836aa7eb1f3a9a718d00c43d83`.

3 accepted, 7 adapted, 3 deferred, 18 rejected. ACCEPTED means byte-identical, ADAPTED means its idea or part of its code was taken over, REJECTED means something here is stronger or it does not apply, DEFERRED means not decided here.

| File | In the checkpoint | Decision | Reason | Tested by |
|---|---|---|---|---|
| `.github/workflows/evidence-registry-validation.yml` | changed | **REJECTED** | Its extra steps test the version 2 receipts | - |
| `.github/workflows/release-evidence.yml` | changed | **REJECTED** | Only a pinned digest of the checkpoint's own file list differs | - |
| `evidence/GITHUB_WIDE_RSI_X_PUBLICATION_REPORT.md` | changed | **DEFERRED** | Same | - |
| `evidence/RSI_X_STAGE20_24_INDEX.md` | new | **REJECTED** | Links to commits that exist only in the bundle, so the links would not work | - |
| `evidence/claim_registry.json` | changed | **REJECTED** | Claims about other code; updated here | evidence/validate_registry.py |
| `evidence/github_repository_inventory.json` | new | **DEFERRED** | Same: a dated survey of 1,030 public repositories | - |
| `evidence/github_wide_publication_ledger.json` | changed | **DEFERRED** | Statements about other repositories that this increment did not check again | - |
| `evidence/investor_evidence_manifest.json` | changed | **REJECTED** | Same | evidence/validate_registry.py |
| `evidence/validate_registry.py` | changed | **ADAPTED** | The rule "a claim must match the file at the commit it names" was already taken over in Stage 20.27 and extended | tests/evidence |
| `improver/evaluation_engine/evaluator.py` | changed | **ADAPTED** | The checkpoint had no approval ledger. Its single worker path is used, behind the ledger | tests/governance/test_entry_points.py |
| `improver/evaluation_engine/security_profile.py` | changed | **ADAPTED** | The attested worker record is added as schema `rsix.worker_run.v3` inside the existing receipt | tests/receipts, test_real_loop.py |
| `improver/invention_engine/invent.py` | changed | **ACCEPTED** | Unchanged from the checkpoint. A new candidate is checked by syntax only and no longer runs in the calling process | test_candidate_never_runs_in_the_calling_process |
| `improver/invention_engine/isolation.py` | new | **ACCEPTED** | Unchanged. The worker measures its own namespaces, identity, mounts, limits and seccomp instead of assuming them | tests/governance/test_real_loop.py |
| `improver/invention_engine/launch.py` | new | **ADAPTED** | One launcher, no weaker fallback. Changed: the ledger is asked before each worker; task answers stay in the parent, which serves pulls and enforces the budget; the checkpoint's own receipt check is removed, because the ledger does it | test_worker_never_receives_the_answers, test_parent_enforces_budget_and_protocol |
| `improver/invention_engine/sandbox.py` | changed | **ACCEPTED** | Unchanged. Static check without a trial run | tests/adversarial/test_sandbox.py |
| `improver/invention_engine/worker.py` | changed | **ADAPTED** | Protocol version 2 without task answers. `random` is loaded before seccomp | test_worker_receipt_is_bound_and_verifiable, test_endless_candidate_is_stopped |
| `quick_verify.sh` | changed | **REJECTED** | Same: only the pinned digest differs | - |
| `run_rsix.py` | changed | **ADAPTED** | Its idea, promotion only after separate verification and authorization, is kept. Its callbacks are replaced by the ledger transaction, which survives a crash | test_real_loop.py, test_entry_points.py |
| `verification/SHA256SUMS.txt` | changed | **REJECTED** | Describes other files; regenerated here | evidence/validate_registry.py |
| `verification/receipt_verifier.py` | changed | **REJECTED** | Version 2 expects a receipt that this program does not write, and expectations supplied by the reviewer. The attested runs are checked by `ledger_verifier.py` instead | test_offline_verifier_finds |
| `verification/stage20_24/README.md` | new | **REJECTED** | Captured version 2 evidence. Kept unchanged in the bundle and in `stage20.24-checkpoint/raw/`; it says nothing about the present code | - |
| `verification/stage20_24/evidence_inventory.json` | new | **REJECTED** | Captured version 2 evidence. Kept unchanged in the bundle and in `stage20.24-checkpoint/raw/`; it says nothing about the present code | - |
| `verification/stage20_24/profiles.json` | new | **REJECTED** | Captured version 2 evidence. Kept unchanged in the bundle and in `stage20.24-checkpoint/raw/`; it says nothing about the present code | - |
| `verification/stage20_24/reproduce.py` | new | **REJECTED** | Captured version 2 evidence. Kept unchanged in the bundle and in `stage20.24-checkpoint/raw/`; it says nothing about the present code | - |
| `verification/stage20_24/results/SHA256SUMS` | new | **REJECTED** | Captured version 2 evidence. Kept unchanged in the bundle and in `stage20.24-checkpoint/raw/`; it says nothing about the present code | - |
| `verification/stage20_24/results/bundle.json` | new | **REJECTED** | Captured version 2 evidence. Kept unchanged in the bundle and in `stage20.24-checkpoint/raw/`; it says nothing about the present code | - |
| `verification/stage20_24/results/expectations.json` | new | **REJECTED** | Captured version 2 evidence. Kept unchanged in the bundle and in `stage20.24-checkpoint/raw/`; it says nothing about the present code | - |
| `verification/stage20_24/results/offline-verifier.json` | new | **REJECTED** | Captured version 2 evidence. Kept unchanged in the bundle and in `stage20.24-checkpoint/raw/`; it says nothing about the present code | - |
| `verification/stage20_24/results/results.json` | new | **REJECTED** | Captured version 2 evidence. Kept unchanged in the bundle and in `stage20.24-checkpoint/raw/`; it says nothing about the present code | - |
| `verification/test_campaign_governance.py` | new | **REJECTED** | Tests the removed callbacks. The same three rules are tested against the ledger | test_runner_needs_an_approver_and_the_committed_parent, test_denied_adoption_keeps_the_incumbent |
| `verification/test_claim_registry.py` | new | **ADAPTED** | Its one case, a file that exists but not at the named commit, is covered | tests/evidence/test_stage20_inventory.py |

This completes [the Stage 20.28 record](STAGE20_28_CHECKPOINT_RECONCILIATION.md), which had left these files open.

**Next action for the deferred files:** check the statements about other repositories again, or leave them as history in the bundle.

## Documents of Stage 20.29

`docs/` on this branch is the public site of `ded67db`. The original files of Stage 20.29 are kept unchanged in [`stage20.29-docs/`](stage20.29-docs/).
