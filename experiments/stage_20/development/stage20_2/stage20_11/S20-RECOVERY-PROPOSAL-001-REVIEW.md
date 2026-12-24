# S20-RECOVERY-PROPOSAL-001 — internal adversarial review

**Formal verdict: FAIL.** The proposal exists and is internally consistent about preserving the original study. It is a seven-line concept for a **separately registered future study**, not a complete preregistration, an amendment to the original study, or a request that could be approved for execution as written. The original Stage 20.2 study remains incomplete.

## Custody and independence

The review baseline is `cba20d2807f0ac1c020a20348f62a2b042b802aa` on `campaign-governed-rsi-stage20-2026-12-22`. The Stage 20.10 manifest reproduces at `0d11729b6d096e71ec9b58dfbf0ee44c61dc984ee7a9cdf41a89c217ecd9e20f`; the frozen Stage 20.2 protocol hashes to `80c86c3981f32ca7e92d8d85de00cf2c5e0c61328fc563b5e569f2d96017c4a6`. All 1,105 inventoried files and the freeze-bound source files matched, including the three interrupted tails. The pre-existing worktree changes were not part of the review. No search, scoring, recovery or adoption worker or study claim was active at the custody check.

The [by-reference proposal snapshot](PROPOSAL_SNAPSHOT.json) pins its exact path, Git tree and blob, 1,775 bytes, SHA-256, creation history, and dependency hashes. The proposal appeared in one commit, at `2026-12-24T18:35:10+00:00`, and had no subsequent edits at review. The original Git blob is the read-only snapshot; this review does not modify or create a competing version of the proposal. This pin is not external custody or a trusted timestamp.

The same Copilot session contributed to the proposal and offline technical work, and conducted this review. A clean extraction independently reran the software path; it did **not** make the reviewer independent. No external reviewer has signed, no approving person or authorized key is identified by the reviewed material, and no experimental or production execution was performed. Independent approval requires a named protocol/statistics reviewer and security reviewer who did not author or implement the proposal and are independent of the candidate system. The registered-study owner or design authority must approve a new frozen protocol after their review. A separate CAIN authority, with authenticated scope and keys, must issue any execution grant to a separately identified principal under MCPGate.

## Original preregistration and recovery

| Original rule | Evidence and consequence |
|---|---|
| Recovery only at immutable search/evaluation boundaries | `STAGE20_2_PROTOCOL.md:7`; `stage20_10/VERIFY.md:9–15`. The recorded cycle prefixes are not terminal boundaries. |
| Matched seeds, controls and resource accounting; seed-block estimand | Protocol lines 9, 13 and 15. New proposals, replacement observations, selective continuation, changes in compute or endpoints, and pooling with a different registration would break the original comparison. |
| No partial-as-complete, available-case inference, dropping blocks, or imputation | Protocol lines 19 and 25. Preserve failures and paired-but-uncommitted records without adjudicating them as completed outcomes. |
| Frozen decision criteria | Protocol line 21. Keep the existing Holm family, two-sided 99% lower-interval criterion and 0.0035 minimum effect for the original registration. Do not repair its inference retroactively. |

Preserved live and sealed: **39/96** completed searches, **3** interrupted, **54** not started, **2/8** complete blocks, **24,320/97,280** held-out rows. Both completed blocks' original 12,160-row archival receipts reproduced from a clean extraction. This review did not rerun scoring. The three verified construction chains are not evidence of improvement.

| Attempt | Durable state | Decision |
|---|---|---|
| Block 2 · G3 TUNED | 29 completed cycles; 11,948 lineages used; job record for batch 87, no durable result | C — preserve only |
| Block 3 · G2 SELF | 20 completed cycles; 9,942 lineages used; batches 60–61 paired but uncommitted; no durable result for 62 | C — preserve only; the pairs are not a terminal decision |
| Block 4 · NEXT G0 | 14 completed cycles; 11,536 lineages used; job record for batch 42, no durable result | C — preserve only |

[Recovery-permission matrix](RECOVERY_PERMISSION_MATRIX.json) distinguishes read-only checks, prohibited old-study operations, and blocked future operations. A pending job record proves neither that the job did not run nor that its result is recoverable. A new execution would create another attempt or measurement opportunity and could double-charge or disguise unknown compute. Using a partial ledger as a terminal would favor arbitrary stopping points. Continuing favorable arms, substituting held-out rows or dropping stopped blocks would make inclusion depend on observed state and change the paired seed-block estimand. The two completed blocks are descriptive history, not matched controls or confirmatory evidence for a new population.

## Scientific and statistical assessment

The proposal specifies checkpoint intent, not experimental design. It does **not** specify changes to tasks, controls, seeds, scoring, evaluation or statistical analysis. That omission is not an implicit promise to reuse or freeze those details. For a new registration, require a distinct ID; frozen task assignments and seed procedure; blinded and disjoint evaluation; fixed controls, compute and stopping rules; scorer and verifier version pins; prespecified inclusion, missingness and negative-result rules; primary and secondary endpoints; an estimator and multiplicity treatment; uncertainty and minimum effect; a justified sample size; and independent evidence and rollback requirements. Include controls for ordinary optimization under the same budgets and test repeatability on fresh tasks. Do not use the incomplete original design as a power estimate for a changed population.

The historical `same_data_selection` scenario produced **4,881/10,000** original-rule false supports (exact binomial 95% interval **47.826%–49.795%**). At 0.0035 the guarded procedures produced **0/10,000** supports in each tested positive-control design (exact two-sided 95% upper limit **0.0369%** each for the simulated support rate). These are scenario-specific intervals, not a population-wide guarantee; the latter numbers are not false-positive estimates. Zero supports does not establish a zero probability.

The proposal does not address interval coverage, repeated testing, adaptive stopping, candidate selection, dependence, covariance, or fresh-task generalization. A revised prospective analysis must distinguish detection power from support under the full rule. If the rule demands an estimate above a nonzero cutoff, precision alone cannot guarantee 80% support when the true effect is exactly at that cutoff; detection against zero and support at a specified alternative are different claims. Predefine error and power criteria, an alternative justified independently of observed outcomes, and the planned sensitivity analyses. Test the full procedure under selection, dependence, informative missingness and matched null and positive controls before unblinding; preserve the adverse original calibration.

## Governance, security and the review challenges

The proposal calls for separated roles and single-use grants, but gives no implementation, trusted time or revocation policy, atomic job/receipt commit point, global replay reservation, or audit of consumed and ambiguous compute. `lifecycle.py:109–192` verifies a signed bundle against supplied pins and tracks execution IDs within that bundle. It neither mediates calls nor proves independent deployment, rollback, globally unique execution, or immutable storage. `GOVERNANCE_EVIDENCE_SCOPE.md:3–7` explicitly excludes live enforcement. Candidate code cannot be given access to prospective evaluator rules, keys, or hidden tasks; pin evaluator and scorer sources outside the candidate's control. Production tests must demonstrate actual **Agent → CAIN → independently authorized approval → MCPGate → worker → independent verifier → ClawX**, genuine state restoration on rollback, complete negative-result retention, and independently witnessed evidence heads. Document which hosts, administrators, key holders and storage operators remain trusted.

The [adversarial results](ADVERSARIAL_RESULTS.json) bind each challenge to a [finding](FINDINGS.json). In the clean replay, **44 regression tests passed**: 28 archived recovery/scoring cases, 7 adversarial archive cases, and 9 offline signed lifecycle cases. Substituted or truncated evidence, missing dependencies and disputed scores were rejected in their test fixtures; signed adoption and rollback checks used disposable keys only. No live security, host resilience, production ClawX or actual MCPGate enforcement claim follows. The pre-existing original custody manifest had no changed entry. The proposal itself was not silently repaired.

**Critical:** C1 missing prospective protocol; C2 unqualified statistical procedure; C3 no verified authority or live enforcement. **Major:** M1 missing crash/recovery and budget semantics; M2 unaddressed completion bias and compute pairing; M3 missing task, seed and measurement isolation; M4 no operational proof of cross-process replay protection, rollback or retention; M5 incomplete future lineage and negative-result policy. **Minor:** N1 ambiguous amendment terminology. See [FINDINGS.json](FINDINGS.json) for exact evidence locations and closure conditions.

**Next authorized step:** preserve the original incomplete study; submit a revised, separately identified proposal to named, materially independent reviewers. Do not execute interrupted searches, generate replacement observations, approve adoption, or run a future experiment under this review.

Original Stage 20 study: **INCOMPLETE**. Scientific qualification and repeatable meta-improvement: **NOT ESTABLISHED**. Governed production adoption: **NOT VERIFIED**. AGI: **NOT ESTABLISHED**. RSI: **EXPERIMENTAL**. Level E: **NOT ESTABLISHED**. Independent external replications: **0**.

## Reproduce

From either checkout, verify the package hashes, internal consistency and proposal bytes:

```sh
review=experiments/stage_20/development/stage20_2/stage20_11
(cd "$review" && sha256sum --strict -c REVIEW_MANIFEST.sha256)
python -IB "$review/verify_review.py"
```

The public review branch contains the sealed review package and the exact proposal blob, not unpublished raw archives or worker logs. These checks do not validate the underlying experiment. For baseline verification, use a checkout containing the pinned original Git object, Python 3.14 and SciPy:

```sh
stage=experiments/stage_20/development/stage20_2
base=cba20d2807f0ac1c020a20348f62a2b042b802aa
review="$stage/stage20_11"
git show "$base:$stage/stage20_10/AMENDMENT_PROPOSAL.md" | sha256sum
git log --follow --format='%H %aI %an' "$base" -- "$stage/stage20_10/AMENDMENT_PROPOSAL.md"
python -IB "$review/verify_review.py" --baseline-repo .
```

For archive replay, follow `stage20_10/VERIFY.md:19–35` with `--recompute-processes` **omitted**; only its optional fresh scorer reproduction uses native scoring. Compare the resulting score witness entries and queue to the pinned Stage 20.10 report, with `recomputed` null for the read-only replay. Its `run_tests.py` command reproduces the 44 offline tests; it does not authorize or start a registered arm.
