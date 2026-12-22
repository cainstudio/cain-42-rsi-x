# Stage 25.35 final report

**Result: PARTIAL. The local evaluation boundary is built and tested. Independent custody, evaluator independence and SESOI are still unresolved, so a confirmatory experiment remains blocked.**

No confirmatory experiment was run. No scientific status changed.

## What now exists

- A custodian process that holds the labels and gives out only budgeted observations.
- A sandbox that runs each candidate without labels, files or network.
- Two scorers, an adjudicator and an analyst in separate processes, with signed records.
- Single-use grants for every protected operation, and a witnessed access log.
- 24 attack scenarios with 136 checks: 13 PASS, 11 PARTIAL, 0 FAIL. Each of the 24 controls that removed a defence made its scenario fail, as it should.

## Findings about earlier work

1. **The older evaluator can leak its labels.** A candidate that passes the repository's validator scored zero regret without a single oracle call. A text search found no stored candidate doing this. The older evaluator must not be used for confirmatory work.
2. **The headline pilot comparison did not use shared tasks.** The two arms were confirmed under different salts. The published −0.05894 stands as recorded, and it still gives no support for improvement.
3. **The pilot SD of 0.054199 divides by n.** The sample SD is 0.05713. The pilot also compared search methods, not successor improvers.
4. **The claim verifier never checked any evidence path**, and three were wrong.
5. **The Stage 25.34 report lists documents that were not published.**
6. **The existing governance layer has three confirmed gaps**, listed in `GOVERNANCE_SCOPE_AUDIT.md`.

## Gates

| Gate | Status | Why |
|---|---|---|
| A. Baseline and historical integrity | PARTIAL | Commit, ancestry, frozen preregistration, pilot data and main checksums verified. Some older manifests do not match and Stage 25.34 lists documents that were never published. Recorded, not altered. |
| B. Holdout architecture quality | PASS | Three options compared; the strongest feasible one chosen and labelled as isolation, not custody. |
| C. Actual custody implementation | PARTIAL | Working and attacked, but with fixture data only, and local root can read everything. |
| D. External custody status | BLOCKED | Needs a person or organisation outside the project. None exists. Remote transport is also not built. |
| E. Evaluator separation | PARTIAL | Seven steps run as separate processes with separate uids. One author wrote them all and one operator runs them. |
| F. Evaluator adversarial resistance | PARTIAL | No scenario failed. Disclosed gaps include collusion, equivalent duplicates, kernel exploits and executor lies before release. |
| G. Governance authorization | PARTIAL | Every new operation has its own tested grant. Stage 25.30 authorization does not cover them, no live authorization exists, and three gaps remain in the older layer. |
| H. SESOI review readiness | PARTIAL | Protocol written. SESOI stays NOT JUSTIFIED: no reviewers, no value evidence, and no pilot on the real endpoint. |
| I. Claim registry integrity | PASS | Bad paths fixed, seven evidence levels, tamper tests. |
| J. README consistency | PASS | README table and status lines are compared with the registry by the verifier. |
| K. Clean-clone reproducibility | PASS | Full suite and verifiers pass in a clean clone on the same host. That is local reproduction only. |
| L. Independent-review readiness | PARTIAL | Code, tests and commands are ready to review. No reviewer has been named and no review has happened. |

## The four target blockers

| Blocker | Before | Now |
|---|---|---|
| Independent holdout custody | Not implemented | Local isolation built; independence NOT ESTABLISHED |
| Holdout adversarial protection | Not run | Tested locally, gaps disclosed |
| Evaluator independence | Specified in part | Separation built; independence NOT ESTABLISHED |
| Evaluator adversarial protection | Not run | Tested locally, gaps disclosed |

## What is needed next

These need people outside the project, not more code:

1. An external custodian, and a separate witness operator (`EXTERNAL_CUSTODIAN_REQUIREMENTS.md`).
2. Two outside reviewers for SESOI (`SESOI_REVIEW_PROTOCOL.md`).
3. An outside security review of `independent_eval/`.

Inside the project: a pilot on the real endpoint using calibration sessions, a remote transport for the custodian, and an authorized fix for the governance gaps.

## Scientific status

AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. RSI-X CLOSURE: NOT ESTABLISHED. SUCCESSOR-IMPROVER IMPROVEMENT: NOT SUPPORTED. CAUSAL INHERITANCE: NOT ESTABLISHED. REPEATED RECURSION: NOT ESTABLISHED. EXTERNAL REPLICATION: NOT ESTABLISHED. STAGE 42: NOT ESTABLISHED.

## Verify

```bash
sudo python3 -B -m tests.independent_eval.run_suite
python3 -B -m unittest tests.independent_eval.test_unprivileged
python3 scripts/verify_claim_registry.py
python3 experiments/stage25_35/build_manifest.py --check
python3 verification/offline_verifier.py --root .
```

A report cannot contain its own commit hash. CI for each commit is on the repository's Actions page.
