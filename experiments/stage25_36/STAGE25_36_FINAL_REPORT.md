# Stage 25.36 final report

**Overall: PARTIAL.** The three governance vulnerabilities are fixed and withstand the attacks tested. The work is not published, because the credential incident is not contained.

## Results

| Area | Result |
|---|---|
| Credential incident | **BLOCKED.** Exposed tokens removed from local stores but not yet revoked |
| Receipt replay, forgery, ledger truncation | **PARTIAL.** Fixed and attacked locally; no outside review |
| Old evaluator | **Retired**, still available for historical use |
| New evaluator rule | **PARTIAL.** No credit without observations; fixture data only |
| Pilot correction | **Done.** The pilot is not evidence about successor improvers |
| Endpoint | **Draft.** Not calibrated or frozen |
| Outside reviewers | **REVIEWERS NOT APPOINTED** |
| Confirmatory experiment | **NOT RUN** |

No scientific claim was raised. AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. RSI-X closure, causal inheritance, repeated recursion, external replication and Stage 42: NOT ESTABLISHED. Successor-improver improvement: NOT SUPPORTED.

## Tests

| Check | Command | Result |
|---|---|---|
| Governance | `python3 -B -m unittest discover -s tests/governance -t .` | 68 passed |
| Governance, defences removed | `python3 -B tests/governance/run_controls.py` | 15 of 15 noticed |
| Old vulnerabilities, on the old code | `python3 -I experiments/stage25_36/reproduce_vulnerabilities.py` | 3 of 3 reproduce |
| Historical fixtures, on the old code | `python3 -B experiments/stage25_36/run_historical_fixtures.py` | 18 of 18 |
| Evaluator attacks (needs root) | `sudo python3 -B -m tests.independent_eval.run_suite` | 27 scenarios: 15 PASS, 12 PARTIAL, 0 FAIL; 27 of 27 controls |
| Grants, gate, custody, registry tampering | `python3 -B -m unittest tests.independent_eval.test_unprivileged` | 21 passed |
| Paired analysis | `python3 -B -m unittest tests.stage25_36.test_paired_analysis` | 3 passed |
| Claim registry | `python3 scripts/verify_claim_registry.py` | 19 claims, no errors |
| Stage manifest | `python3 experiments/stage25_36/build_manifest.py --check` | Match |
| Offline verifier, tamper tests | `python3 verification/offline_verifier.py --root .`; `python3 verification/tamper_tests/tamper_test.py --root .` | 65 of 65; 3 of 3 |

All were run in the working copy and in a fresh local clone, and the evaluator and governance suites also under Python 3.11 in a container. The corrected A27 test was run under Python 3.14 only. **CI on the final commit: NOT RUN.**

## Failures and weaknesses found on the way

- Three of the first 15 governance controls had no effect, because a second defence hid the removal. Tests that reach each defence directly were added.
- The new evaluator rule crashed the custodian when no run had been committed. Fixed.
- **Found 2026-12-23, after commit `d9f1ce6`:** the A27 control passed or failed by chance (6 failures in 12 runs). That commit's 27 of 27 was one lucky run. The defence always held. The test was corrected, and the full suite then gave 27 of 27 twice. Details are in `EVALUATOR_ADVERSARIAL_TEST_RESULTS.md`.
- An earlier statement that Stage 25.35 was pushed without an exposed token was wrong. See the incident report.
- `SESOI_REVIEW_PROTOCOL.md` is public and shows which thresholds need fewer samples. Reviewers must not see it before answering.

## Main limits

- Whoever administers the machine can defeat every local protection.
- No real approver key exists, so no protected operation can currently be authorized. That is the safe state.
- The same assistant wrote the fixes and the attacks. An outside reviewer may find what it missed.
- The rule that the chosen arm must itself be observed is a judgement that needs statistical review.

## What is needed next, in order

1. Owner: revoke the exposed tokens, review the security log, create a repository-limited token. Steps are in `GITHUB_CREDENTIAL_INCIDENT_REPORT.md`.
2. Then: confirm revocation, publish, and run CI on the published commit.
3. Owner: decide whom to invite, using `EXTERNAL_REVIEW_RECRUITMENT_PACKAGE.md`.
