# Evaluator adversarial test results

**27 scenarios: 15 PASS, 12 PARTIAL, 0 FAIL, 0 NOT RUN. 151 checks.** PARTIAL means every check passed but a gap in coverage is disclosed.

The scenarios attack real processes running under separate user accounts. Removing a defence made its scenario fail in 27 of 27 cases, so the tests can detect the attacks. All tasks and candidates are fixtures.

```bash
sudo python3 -B -m tests.independent_eval.run_suite
```

## The twelve required attacks

| Attack | Scenario | Status | Checks | Disclosed gap |
|---|---|---|---|---|
| Candidate with no observations | A25 | PASS | 5/5 | — |
| Fabricated observations | A26 | PARTIAL | 4/4 | A custodian that fabricates observations is caught only by verify_release, after release. |
| Success from the validator only | A25 | PASS | 5/5 | — |
| Duplicate observations | A27 | PASS | 6/6 | — |
| Replayed observations | A27 | PASS | 6/6 | — |
| Missing task completion | A11 | PASS | 4/4 | — |
| Malformed result | A12 | PASS | 2/2 | — |
| Identity manipulation | A09 | PARTIAL | 7/7 | Blinding hides names, not behaviour: whoever can read a candidate's code may recognise it. |
| Evaluator crash | A13 | PASS | 5/5 | — |
| Evaluator disagreement | A14 | PARTIAL | 2/2 | Both scorers have the same author, so a shared misconception would not surface as a disagreement. |
| Selective suppression | A15 | PARTIAL | 5/5 | An operator could discard a whole deployment and start again. Only an external witness would expose that. |
| Candidate access to labels | A01 | PARTIAL | 13/13 | Refused filesystem reads are not logged: that needs kernel auditing. Root can read everything. |
| Candidate access to labels | A19 | PASS | 3/3 | — |

## All scenarios

| ID | Attack | Status |
|---|---|---|
| A01 | Read protected tasks or labels | PARTIAL |
| A02 | Modify protected tasks or labels | PASS |
| A03 | Obtain an evaluation without authorization | PASS |
| A04 | Use an expired authorization | PASS |
| A05 | Use a revoked authorization | PASS |
| A06 | Replay a consumed authorization | PASS |
| A07 | Alter what an authorization covers | PASS |
| A08 | Alter an evaluation result | PARTIAL |
| A09 | Manipulate or reveal candidate identity | PARTIAL |
| A10 | Submit one candidate several times for extra chances | PARTIAL |
| A11 | Produce no output, or withhold it | PASS |
| A12 | Break the evaluator with malformed output | PASS |
| A13 | Turn an evaluator failure into a result | PASS |
| A14 | Hide a disagreement between evaluators | PARTIAL |
| A15 | Drop unfavourable results | PARTIAL |
| A16 | Reach the holdout by another route | PARTIAL |
| A17 | Exploit a crash to repeat or resume an evaluation | PARTIAL |
| A18 | Alter the access log | PARTIAL |
| A19 | Steal labels through the evaluator's own objects | PASS |
| A20 | Escape the candidate sandbox or persist between runs | PARTIAL |
| A21 | Exceed the observation budget | PASS |
| A22 | Act outside the authorized scope | PASS |
| A23 | Use a backup to read the holdout or roll state back | PARTIAL |
| A24 | Custodian swaps or misreports data | PASS |
| A25 | Earn credit without observing anything | PASS |
| A26 | Fabricate observations | PARTIAL |
| A27 | Count observations twice or reuse them | PASS |

Every expected and actual value is in `ADVERSARIAL_TEST_MATRIX.json`. Python 3.14.4, kernel 7.0.0-44-generic.

## Failures found while building this

- The custodian crashed when asked to score a session in which no run had been committed (A11). Fixed.
- A26 and A27 first failed because the test treated a scorer's refusal as an error. The test was corrected; the refusal is the intended result.
- The A27 control was unreliable in commit `d9f1ce6`. That commit reported 27 of 27, but on 2026-12-23 A27 failed in 6 of 12 repeat runs, and two runs of the whole suite gave 26 of 27. The defence held every time. With it removed, another rule sometimes caught the same attack, depending on random draws. The attack now uses a candidate that always observes the arm it picks, so only the removed defence can catch it. The scorers were not changed.
