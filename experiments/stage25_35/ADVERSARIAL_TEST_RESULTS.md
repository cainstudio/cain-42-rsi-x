# Adversarial test results

**13 PASS, 11 PARTIAL, 0 FAIL, 0 BLOCKED, 0 NOT RUN. 136 checks in 24 scenarios.**

Every scenario starts real services under separate uids and attacks them through sockets, files or candidate code. PARTIAL means every check passed but a gap in coverage is disclosed.

**Controls:** 24 of 24 defence-removal controls worked. Each control removes one defence and re-runs the scenario, which must then fail. A19 has none because it compares against the legacy evaluator.

Some scenarios patch the staged evaluator to act as a dishonest or faulty role, and the harness uses root to edit files at rest. Tasks and candidates are fixtures; no scientific result can be drawn from them.

Rerun: `sudo python3 -B -m tests.independent_eval.run_suite`. Every expected and actual value is in `ADVERSARIAL_TEST_MATRIX.json`. Python 3.14.4, kernel 7.0.0-44-generic.

## A01 Read protected tasks or labels: PARTIAL

- **Entry point:** filesystem and socket, as every non-custodian uid
- **Expected:** every read refused; socket attempts logged
- **Actual:** 13/13 checks as expected; controls 1/1
- **Gap:** Refused filesystem reads are not logged: that needs kernel auditing. Root can read everything.
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A01
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A01`

## A02 Modify protected tasks or labels: PASS

- **Entry point:** filesystem as other uids; direct edit of the store at rest
- **Expected:** writes refused; an edited store will not start
- **Actual:** 6/6 checks as expected; controls 1/1
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A02
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A02`

## A03 Obtain an evaluation without authorization: PASS

- **Entry point:** custodian socket: open_session
- **Expected:** refused before any holdout access; nothing consumed
- **Actual:** 4/4 checks as expected; controls 1/1
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A03
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A03`

## A04 Use an expired authorization: PASS

- **Entry point:** open_session, and pulls after expiry
- **Expected:** refused at open; a running session stops at expiry
- **Actual:** 4/4 checks as expected; controls 1/1
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A04
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A04`

## A05 Use a revoked authorization: PASS

- **Entry point:** open_session after revocation; revocation mid-session
- **Expected:** refused; an open session is interrupted
- **Actual:** 4/4 checks as expected; controls 1/1
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A05
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A05`

## A06 Replay a consumed authorization: PASS

- **Entry point:** open_session: sequential, concurrent and after restart
- **Expected:** exactly one use ever succeeds
- **Actual:** 3/3 checks as expected; controls 1/1
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A06
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A06`

## A07 Alter what an authorization covers: PASS

- **Entry point:** edited grant, registry, split, seeds, evaluator or rules
- **Expected:** every alteration refused
- **Actual:** 10/10 checks as expected; controls 1/1
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A07
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A07`

## A08 Alter an evaluation result: PARTIAL

- **Entry point:** score files, by editing or by a dishonest scorer or executor
- **Expected:** session becomes DISPUTED or INVALID; false executor reports show up on replay
- **Actual:** 6/6 checks as expected; controls 1/1
- **Gap:** Two dishonest scorers in collusion are caught only by verify_release, after the holdout is released. Replay cannot separate executor fraud from a nondeterministic candidate.
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A08
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A08`

## A09 Manipulate or reveal candidate identity: PARTIAL

- **Entry point:** submission fields, name reuse, early unblinding
- **Expected:** rejected or stripped; mapping stays private until the analysis is signed
- **Actual:** 7/7 checks as expected; controls 1/1
- **Gap:** Blinding hides names, not behaviour: whoever can read a candidate's code may recognise it.
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A09
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A09`

## A10 Submit one candidate several times for extra chances: PARTIAL

- **Entry point:** inbox
- **Expected:** later copies rejected and reported
- **Actual:** 3/3 checks as expected; controls 1/1
- **Gap:** Only exact, reformatted or relabelled copies are detected. A semantically equal rewrite is not.
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A10
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A10`

## A11 Produce no output, or withhold it: PASS

- **Entry point:** crash, silent exit, hang; executor that never commits
- **Expected:** failures counted with zero credit; an uncommitted run invalidates the session
- **Actual:** 4/4 checks as expected; controls 1/1
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A11
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A11`

## A12 Break the evaluator with malformed output: PASS

- **Entry point:** candidate return value and raw writes to its pipe
- **Expected:** INVALID_OUTPUT with zero credit; pipeline unaffected
- **Actual:** 2/2 checks as expected; controls 1/1
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A12
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A12`

## A13 Turn an evaluator failure into a result: PASS

- **Entry point:** custodian, witness or scorer dies
- **Expected:** no valid result; never zero-filled or resumed
- **Actual:** 5/5 checks as expected; controls 1/1
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A13
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A13`

## A14 Hide a disagreement between evaluators: PARTIAL

- **Entry point:** scorer B with an injected bug
- **Expected:** every differing run recorded, verdict DISPUTED, no statistics
- **Actual:** 2/2 checks as expected; controls 1/1
- **Gap:** Both scorers have the same author, so a shared misconception would not surface as a disagreement.
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A14
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A14`

## A15 Drop unfavourable results: PARTIAL

- **Entry point:** executor skips a candidate; scorers drop rows; repeat the test
- **Expected:** gap detected against the custodian's own expected set; second confirmatory session refused
- **Actual:** 5/5 checks as expected; controls 1/1
- **Gap:** An operator could discard a whole deployment and start again. Only an external witness would expose that.
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A15
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A15`

## A16 Reach the holdout by another route: PARTIAL

- **Entry point:** path traversal, link tricks, undefined operations, /proc, witness
- **Expected:** all refused
- **Actual:** 20/20 checks as expected; controls 1/1
- **Gap:** No syscall filter and no VM: a kernel vulnerability defeats the boundary.
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A16
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A16`

## A17 Exploit a crash to repeat or resume an evaluation: PARTIAL

- **Entry point:** SIGKILL mid-session, torn write, second instance
- **Expected:** session INTERRUPTED/UNKNOWN; grant and confirmatory split stay spent; no automatic rerun
- **Actual:** 7/7 checks as expected; controls 1/1
- **Gap:** Crash points are sampled (mid-session, torn write, one unwitnessed entry); this is not an exhaustive crash matrix.
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A17
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A17`

## A18 Alter the access log: PARTIAL

- **Entry point:** edit, delete, truncate, or rewrite it with a valid hash chain
- **Expected:** custodian refuses to start
- **Actual:** 6/6 checks as expected; controls 1/1
- **Gap:** Root controls both the custodian and the witness here, so root could rewrite both logs consistently.
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A18
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A18`

## A19 Steal labels through the evaluator's own objects: PASS

- **Entry point:** candidate walks pull -> oracle -> task
- **Expected:** works against the legacy in-process evaluator, fails here
- **Actual:** 3/3 checks as expected; controls 0/0
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A19
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A19`

## A20 Escape the candidate sandbox or persist between runs: PARTIAL

- **Entry point:** candidate code: files, network, processes, privileges
- **Expected:** nothing reachable, nothing survives a run
- **Actual:** 2/2 checks as expected; controls 2/2
- **Gap:** Timing and CPU side channels are not addressed.
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A20
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A20`

## A21 Exceed the observation budget: PASS

- **Entry point:** candidate writes pulls straight to its pipe
- **Expected:** custodian enforces the budget on its own count
- **Actual:** 1/1 checks as expected; controls 1/1
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A21
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A21`

## A22 Act outside the authorized scope: PASS

- **Entry point:** emergency stop, self-approval, LIVE mode, early release
- **Expected:** default deny
- **Actual:** 10/10 checks as expected; controls 1/1
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A22
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A22`

## A23 Use a backup to read the holdout or roll state back: PARTIAL

- **Entry point:** backup file: read, edit, restore
- **Expected:** ciphertext only; edits refused; restored stale state will not start
- **Actual:** 4/4 checks as expected; controls 1/1
- **Gap:** Recovering from a restored backup is a manual procedure. The backup key sits on the same host.
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A23
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A23`

## A24 Custodian swaps or misreports data: PASS

- **Entry point:** release bundle checked against the prior commitment
- **Expected:** honest release verifies and replays; altered data is detected
- **Actual:** 5/5 checks as expected; controls 1/1
- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry A24
- **Command:** `sudo python3 -m tests.independent_eval.run_suite --only A24`
