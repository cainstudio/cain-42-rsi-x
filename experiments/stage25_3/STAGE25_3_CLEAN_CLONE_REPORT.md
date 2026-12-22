# Clean Clone Report

Status: PASS (local clean clone, same machine; NOT independent external replication)

- Remote: https://github.com/cainstudio/cain-42-rsi-x.git
- Branch: stage19-full-rsi-closure-2026-12-22
- Commit: 7314d31
- Clone location: /tmp/opencode/cain-42-rsi-x-clean-7314d31

Commands/results:
- `python3 verification/offline_verifier.py --root .` => PASS
- `python3 verification/tamper_tests/tamper_test.py --root .` => PASS
- `PYTHONPATH=. python3 -m unittest discover -s tests/governance` => OK (25 tests)
- `PYTHONPATH=. python3 experiments/stage25/run_verifier_fixture_suite.py` => 18/18 PASS

Limitations: same machine, no external replication, no OS-hard resource tests, no G0-G3 experiment reproduction.
