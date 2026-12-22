# CAIN-42 action receipts (development version, not used by any experiment yet)

**NO AUTHORIZATION -> NO EXECUTION.** An improver proposes one exact action. A separate service decides (default: no), signs a receipt for that action, runs it once inside a sandbox and records everything in a signed, hash-chained log.

- `SPEC.md`: the rules, the receipt, the log, and what is not covered.
- `service.py`: authority and execution gateway. Decisions use the MCPGate Core policy engine (`mcpgate/`, unchanged copy of commit a66187e).
- `verify_log.py`: offline check of a log, standard library only, does not import the service.
- `test_receipts.py`: attacks through the real socket as an unprivileged user. `evidence/`: the recorded run.

## Tested on 2026-12-22
70 tests, 0 failed (`evidence/results.json`: expected and actual result of each). Covered: no receipt, forged, modified, replayed, expired and revoked receipts, changed payload, another user, six simultaneous uses, limits above policy, network and file access from a program, memory, time, output and process limits, revocation and stop during a run, crash and restart, a weaker policy proposed by the improver, inheritance of a rejected program, and a shortened or altered log.
Rollback voids every earlier receipt, and a removed program cannot be inherited again.
Found and fixed during these tests: the sandbox did not start at first (a wrong systemd option), and a program kept running after a crash of the service until its time limit. The service now tests its sandbox at every start and kills leftover programs. Found by a reviewer's questions on the specification, after the first version (3ac8879) was published: a removed program could be inherited again after a rollback, and one kind of malformed request was refused without a log entry. Both are fixed and tested.

## Second tester
Another session attacked the service from `SPEC.md` alone, without reading the code. It found three weaknesses, all fixed since: programs of different runs could exchange data through shared memory, a flood of connections could delay the owner's stop by up to 20 seconds, and the 16 MB limit on temporary files did not work. Its script, run again by the author on the fixed version (`evidence/second_tester/`): 49 cases, 47 blocked, 1 observation, 1 not blocked. The open one sends the owner's stop through the public socket while root floods it; the owner now has a separate socket, and that path is covered by the main tests (stop within 1 second).

## Check it
    python3 -I verify_log.py evidence/log.jsonl evidence/policies --anchor $(cat evidence/ANCHOR.txt)
    sudo python3 -B test_receipts.py /tmp/receipt-tests      # needs systemd and python3-cryptography

## What this does not show
- **It is not evidence of recursive self-improvement.** The two generations in the recorded run are square-root programs written by hand to exercise the path.
- Stage 20 does not run under this service. Stage 20 has its own governor, `experiments/stage_20/governor20.py` on its branch.
- The improver learns whether each evaluation passed. Repeated tries leak information about the evaluator.
- Service, verifier and main tests were written by one AI session; the second tester is another session of the same model and owner. No outside security audit has been made.
- Authority and gateway are one root process on one machine. Root on that machine, or a stolen authority key, defeats it; only a log head published elsewhere exposes a rewritten log.
- The owner key in the tests is a throw-away key. A real deployment needs one held by a person on another machine.
