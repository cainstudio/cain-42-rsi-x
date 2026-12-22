# CAIN-42 action receipts (development version, not used by any experiment yet)

**NO AUTHORIZATION -> NO EXECUTION.** An improver proposes one exact action. A separate service decides (default: no), signs a receipt for that action, runs it once inside a sandbox and records everything in a signed, hash-chained log.

- `SPEC.md`: the rules, the receipt, the log, and what is not covered.
- `service.py`: authority and execution gateway. Decisions use the MCPGate Core policy engine (`mcpgate/`, unchanged copy of commit a66187e).
- `verify_log.py`: offline check of a log, standard library only, does not import the service.
- `test_receipts.py`: attacks through the real socket as an unprivileged user. `evidence/`: the recorded run.

## Tested on 2026-12-22
59 tests, 0 failed (`evidence/results.json`: expected and actual result of each). Covered: no receipt, forged, modified, replayed, expired and revoked receipts, changed payload, another user, six simultaneous uses, limits above policy, network and file access from a program, memory, time, output and process limits, revocation and stop during a run, crash and restart, a weaker policy proposed by the improver, inheritance of a rejected program, and a shortened or altered log.
Found and fixed during these tests: the sandbox did not start at first (a wrong systemd option), and a program kept running after a crash of the service until its time limit. The service now tests its sandbox at every start and kills leftover programs.

## Check it
    python3 -I verify_log.py evidence/log.jsonl evidence/policies --anchor $(cat evidence/ANCHOR.txt)
    sudo python3 -B test_receipts.py /tmp/receipt-tests      # needs systemd and python3-cryptography

## What this does not show
- **It is not evidence of recursive self-improvement.** The two generations in the recorded run are square-root programs written by hand to exercise the path.
- Stage 20 does not run under this service. Stage 20 has its own governor, `experiments/stage_20/governor20.py` on its branch.
- Service, verifier and tests were written by the same AI session. No outside security audit has been made.
- Authority and gateway are one root process on one machine. Root on that machine, or a stolen authority key, defeats it; only a log head published elsewhere exposes a rewritten log.
- The owner key in the tests is a throw-away key. A real deployment needs one held by a person on another machine.
