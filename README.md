# RSI-X (CAIN-42 RSI-X proof-of-work)

**AGI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED. Scoped evidence only.**

This repository contains a runnable, stdlib-only recursive-self-improvement harness that produces
measurable evidence for the 7 demanded outcomes within a synthetic, auditable scope.


## Stage 19 Closure Audit (2026-12-22)

**Verdict: NOT CLOSED.** A Stage 19 closure audit package was added under [`stage19/`](stage19/). It independently recomputes key published metrics (stdlib-only, no campaign imports) and records verifier outputs.

- Overall: **NOT CLOSED** (full recursive self-improvement loop not demonstrated)
- Second-order RSI: **NOT SUPPORTED** (Campaign2/3 confirmatory CIs include 0; Campaign3 selected policy within random-policy range)
- Sustained compounding: **NOT ESTABLISHED** (G1 jump then plateau/regressions)
- Transfer: **SYNTHETIC ONLY**
- Independent external replication: **NOT ESTABLISHED** (0)
- Integrity finding: existing `verification/SHA256SUMS.txt` is stale for 5 files; offline verifier/tamper baseline fail (preserved in `stage19/`).

See: [`stage19/STAGE19_FINAL_CLOSURE_REPORT.md`](stage19/STAGE19_FINAL_CLOSURE_REPORT.md), [`stage19/closure_matrix.md`](stage19/closure_matrix.md), [`stage19/BLOCKERS.md`](stage19/BLOCKERS.md).


## RSI-X GUARDRAILS AND EVIDENCE BOUNDARIES

**Status:** AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. RSI-X CLOSURE: NOT ESTABLISHED. IMPROVER IMPROVEMENT: NOT SUPPORTED. CAUSAL INHERITANCE: NOT ESTABLISHED. REPEATED RECURSION: NOT ESTABLISHED. EXTERNAL REPLICATION: NOT ESTABLISHED. STAGE 42: NOT ESTABLISHED.

**Independent holdout custody: NOT ESTABLISHED. Evaluator independence: NOT ESTABLISHED.** Stage 25.35 adds local technical isolation, tested with fixture data. No confirmatory experiment has been run.

- **No authorization, no execution.** Protected operations require signed, scoped authorization; default-deny.
- **Human/independent authorization boundary.** Self-approval/agent approval forbidden by policy.
- **Immutable historical evidence.** Negative/failed/interrupted results preserved.
- **No retroactive prereg changes.** Confirmatory prereg must be frozen before execution.
- **No confirmatory holdout access during development.** Live confirmatory use is disabled in code (`mode_not_enabled`).
- **Equal compute/opportunity required** for comparative claims.
- **Independent scoring required** for confirmatory claims.
- **No automatic promotion of failed generations.**
- **No unsupported RSI/AGI/recursive-closure claims.**
- **Local verification != public publication != independent reproduction != external replication.**

| Claim | Required evidence | Current status | Evidence location |
|---|---|---|---|
| Governance enforcement | Adversarial auth/execution tests | PARTIAL (local bounded) | `governance/`, `tests/governance/` |
| Receipt replay protection | Replay attacks across threads, processes, restarts and lost state | PARTIAL (fixed and attacked locally) | `experiments/stage25_36/RECEIPT_REPLAY_REMEDIATION.md` |
| Receipt authenticity | Public-key signatures, forgery attacks | PARTIAL (no real approver key yet) | `experiments/stage25_36/RECEIPT_AUTHENTICITY_REMEDIATION.md` |
| Ledger truncation detection | Checkpoint outside the ledger, rollback attacks | PARTIAL (host administrator can still roll back) | `experiments/stage25_36/LEDGER_TRUNCATION_REMEDIATION.md` |
| Evaluation authorization | Scoped single-use grants, adversarial tests | PARTIAL (fixture mode only) | `independent_eval/grants.py`, scenarios A03–A07, A22 |
| Local holdout isolation | Executable custody, adversarial tests | PARTIAL (single operator has root) | `independent_eval/custodian.py`, scenarios A01, A02, A16–A18, A23, A24 |
| Independent holdout custody | Custodian outside the project | NOT ESTABLISHED | `experiments/stage25_35/EXTERNAL_CUSTODIAN_REQUIREMENTS.md` |
| Local evaluator separation | Separate processes, adversarial tests | PARTIAL (same author, same host) | `independent_eval/`, scenarios A08–A15, A19–A21 |
| Evaluator validity | No credit without recorded observations | PARTIAL (fixture data, one author) | `experiments/stage25_36/EVALUATOR_VALIDITY_SPEC.md`, scenarios A25–A27 |
| Evaluator independence | Evaluation by an unrelated party | NOT ESTABLISHED | `experiments/stage25_35/EVALUATOR_ARCHITECTURE.md` |
| External witness independence | Log witness run by an outside party | NOT ESTABLISHED | `experiments/stage25_36/EXTERNAL_REVIEW_RECRUITMENT_PACKAGE.md` |
| Scientific endpoint validity | Calibrated endpoint with working controls | NOT ESTABLISHED | `experiments/stage25_36/SUCCESSOR_IMPROVER_ENDPOINT.md` (draft) |
| Successor-improver improvement | Frozen, powered, independent confirmatory experiment | NOT SUPPORTED | `experiments/stage25_33/`, `experiments/stage25_32/` |
| Causal inheritance | Controlled inheritance ablations | NOT ESTABLISHED | `experiments/stage25_32/CAUSAL_INHERITANCE_AUDIT.md` |
| Repeated recursion | Multiple successful successor-improver generations | NOT ESTABLISHED | — |
| Transfer | Protected out-of-distribution evaluation | NOT ESTABLISHED | `experiments/transfer/` (synthetic only) |
| Independent reproduction | Independent implementation/recalculation | NOT ESTABLISHED | local clean-clone only |
| External replication | Unrelated external research group | NOT ESTABLISHED | — |
| Full RSI-X closure | All required scientific + governance gates | NOT ESTABLISHED | `stage19/`, `experiments/stage25_*/` |

### Known vulnerabilities, incident and review status (Stage 25.36)

| Vulnerability in `governance/` | Reproduced | Fixed | Attacked locally | Independently reviewed |
|---|---|---|---|---|
| One receipt could be used repeatedly when no ledger was attached | Yes | Yes | Yes | **No** |
| Anyone able to check a receipt could forge one | Yes | Yes | Yes | **No** |
| Deleting the end of the ledger went unnoticed | Yes | Yes | Yes | **No** |

- **Authorization of the fix.** The owner instructed it in writing. No signed receipt exists, because no approver key has ever been created ([details](experiments/stage25_36/GOVERNANCE_MIGRATION_AND_COMPATIBILITY.md)).
- **Old evaluator retired.** `improver/evaluation_engine/evaluator.py` is `UNSAFE_FOR_CONFIRMATORY_USE`: it credits candidates that observed nothing, and candidates can read its labels ([notice](experiments/stage25_36/EVALUATOR_RETIREMENT_NOTICE.md)).
- **Pilot corrected.** The Stage 25.33 pilot compared two search methods on different tasks. It is not evidence about successor improvers ([correction](experiments/stage25_36/PILOT_METHODOLOGY_CORRECTION.md)).
- **Credential incident.** GitHub tokens with full account access were exposed on the development machine. Containment is claimed only once the report shows verified revocation and replacement ([status](experiments/stage25_36/GITHUB_CREDENTIAL_INCIDENT_REPORT.md)).
- **Outside reviewers: NOT APPOINTED.** All testing so far was done by the project itself.

### Evaluation boundary (Stage 25.35, updated in 25.36)

- **Holdout.** A custodian process under its own uid holds the tasks, labels and observation keys. It publishes commitments before any evaluation and allows one confirmatory session, even after a crash. Its hash-chained log is mirrored to a witness process.
- **Evaluator.** Each candidate runs in a fresh process with no network, no writable files and no labels. It gets observations through a pipe, within a budget the custodian enforces. Two scorers, an adjudicator and an analyst run under separate uids and sign their records. Gaps and disagreements make a session invalid.
- **Authorization.** Sealing, evaluation, label access, release and backup each need a signed grant bound to exact hashes. Grants expire, can be revoked and work once.
- **Trust boundary.** Whoever has root on the host can defeat all of this. That is why it is isolation and not custody.
- **Test results.** 27 attack scenarios: 15 PASS, 12 PARTIAL, 0 FAIL ([details](experiments/stage25_36/EVALUATOR_ADVERSARIAL_TEST_RESULTS.md)). PARTIAL means every check passed but a gap in coverage is disclosed.
- **Known weakness in earlier campaigns.** The older in-process evaluator lets a candidate that passes the repository's own validator read the labels, giving zero regret with no oracle calls (A19). A text search found no use of this in the stored inventions or generations. That evaluator is now retired.

```bash
sudo python3 -B -m tests.independent_eval.run_suite          # all scenarios, each also with its defence removed
python3 -B -m unittest tests.independent_eval.test_unprivileged
python3 scripts/verify_claim_registry.py                     # registry vs README vs evidence
```

Machine-checkable registry: `experiments/stage25_33/CLAIM_REGISTRY.json`. Reports: `experiments/stage25_36/STAGE25_36_FINAL_REPORT.md`, `experiments/stage25_35/STAGE25_35_FINAL_REPORT.md`.

## Latest evidence snapshot (2026-12-22, branch `stage19-full-rsi-closure-2026-12-22`)

**Status (unchanged):** AGI NOT ESTABLISHED. RSI-X CLOSURE NOT ESTABLISHED. Improver improvement NOT SUPPORTED. Causal inheritance NOT ESTABLISHED. Repeated recursion NOT ESTABLISHED. External replication NOT ESTABLISHED.

**New evidence added (Stage 25.x, local/clean-clone verified where noted):**
- Governance lifecycle (real code): signed receipts (Ed25519 since Stage 25.36, HMAC-SHA256 before), hash-chained/Merkle ledger with an outside checkpoint, default-deny gateway, atomic single-use consume, revocation/expiry/payload/op/target/policy binding. (`governance/`)
- Adversarial governance tests: 25 PASS (local). (`tests/governance/`, `experiments/campaign4f11/`, `experiments/campaign4f12/`)
- Bounded governed execution: authorized campaign2/campaign3 completed under dual guards; 5 campaign entrypoints blocked on unauthorized subprocess (0 mutations observed). (`experiments/stage25_19/`, `experiments/stage25_20/`, `experiments/stage25_17/`)
- Execution-state durability: durable execution-state module + parent-side completion verification + forged-child rejection + SIGKILL crash classified UNKNOWN (no false completion). (`governance/execution_state.py`, `experiments/stage25_24/`–`stage25_29/`)
- CI: verify-evidence workflow fixed and passing on final head (see Actions). (`.github/workflows/verify.yml`)
- Evidence index: 739-file master inventory. (`experiments/stage25_15/STAGE25_15_MASTER_EVIDENCE_INVENTORY.json`)
- Stage 25.31 (protocol draft, NOT frozen / NOT executed): (`experiments/stage25_31/`)

**Reproduce (local):**
```bash
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
PYTHONPATH=. python3 -m unittest discover -s tests/governance -v
python3 experiments/stage25_36/run_historical_fixtures.py   # Stage 25 fixtures, run on the code they were written for
```

## What is real here
- Actual source code for an improver (candidate generation, invention engine, adaptive selection, self-modification, evaluation).
- G0-G5 frozen generation snapshots with lineage/config/mechanism/policy/candidates.
- Autonomous invention records: grammar-synthesized programs, AST+sandbox validated, with provenance.
- Second-order experiment: G0 vs G5 improver policy discovery yield under equal budget.
- Compounding/transfer/equal-compute/ablation measurements with bootstrap CIs.
- Raw JSON/CSV results, checksums, offline verifier, tamper test.

## Run
```bash
python3 run_rsix.py run --out .
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
```

## Key results (sealed suite, 5 seeds, bootstrap 95% CI)
- G0 mean quality: 0.4584 [0.3672, 0.5280]
- G5 mean quality: 0.5648 [0.5255, 0.6038]
- G5-G0 delta: +0.1064 [0.0296, 0.1833] (one-sided p=0.0000)
- Second-order policy-yield delta (G5-G0): +0.0098 [-0.0309, 0.0500]
- Transfer delta (G5-G0): +0.2339
- Random-search control (same budget): 0.4441

## Evidence map
- Outcome 1 (smarter improver): `improver/`, `generations/*/policy_after.json`, `experiments/second_order/`
- Outcome 2 (autonomous invention): `inventions/INVENTION_PROVENANCE.json`, `inventions/candidates/`, `inventions/validated/`
- Outcome 3 (self-improving architecture): `improver/self_modification/`, `experiments/second_order/`, `results/ablations/frozen_policy_ablation.json`
- Outcome 4 (generational inheritance): `generations/G0..G5/`, `experiments/inheritance/`
- Outcome 5 (compounding): `experiments/compounding/`, `results/statistics/generational_comparison.*`
- Outcome 6 (transfer): `experiments/transfer/`
- Outcome 7 (reproducible proof): `verification/`, `run_rsix.py`, `results/raw` (embedded in generation artifacts), checksums

## Limits
See `reports/LIMITATIONS.md`. This is scoped evidence, not AGI/full-RSI proof.


## Campaign 3 (2026-12-20) — measurement-fidelity fix + second-order retest

**AGI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED.**

**Diagnosed bottleneck (evidence-backed):** Campaign 2 second-order meta-evaluation used `evaluate_policy` with `sel_seeds = seeds[:1]` (1 discovery seed), producing noise-dominated policy-yield estimates (delta=+0.00525, 95% CI [-0.02055, 0.03087], p=0.332, INCONCLUSIVE/NOT SUPPORTED).

**Intervention (minimal, justified):** `improver/evaluation_engine/evaluator.py` adds `use_all_seeds` (default `False` preserves legacy behavior/reproducibility). Campaign 3 uses all provided discovery seeds with paired episode design. No promotion criteria weakened.

**Results (honest):**
- Variance comparison (20 paired episodes, G0 vs G5): legacy sd=0.07533 / CI width=0.06390; improved sd=0.06921 / CI width=0.05942 (sd ratio 0.919, CI width ratio 0.930) → **modest noise reduction**.
- Confirmatory second-order (improved protocol, 20 paired episodes, equal budget): selected=G9. delta=+0.02126, 95% CI [-0.00907, 0.05019], one-sided p=0.0853 → **INCONCLUSIVE/NOT SUPPORTED**.
- Random-policy null control (5 random policies, same episodes/budget): selected beats 4/5 random policies but one random policy scored higher (+0.02276 vs +0.02126) → **SELECTED_WITHIN_RANDOM_RANGE**.

**Meaning:** The measurement defect was real and the fix modestly reduced noise. The second-order claim remains unsupported. The selected policy does not reliably beat random policy mutations under equal budget in this synthetic task family. This is a negative but informative result.

**Artifacts:** `experiments/campaign3/preregistration_campaign3.json`, `experiments/campaign3/variance_comparison.json`, `experiments/campaign3/second_order_campaign3.json`, `experiments/campaign3/random_policy_null.json`, `experiments/campaign3/verification.json`, `experiments/campaign3/manifest_sha256.json`, `reports/CAMPAIGN3_REPORT.md`, `scripts/verify_campaign3.py`.

**Verify:** `python3 scripts/verify_campaign3.py`
