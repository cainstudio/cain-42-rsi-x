# Third-Party Audit Guide (Stage 25.3)

## First-pass (quick)
1. `git clone https://github.com/cainstudio/cain-42-rsi-x.git && cd cain-42-rsi-x && git checkout stage19-full-rsi-closure-2026-12-22`
2. `python3 verification/offline_verifier.py --root .`
3. `python3 verification/tamper_tests/tamper_test.py --root .`
4. `PYTHONPATH=. python3 -m unittest discover -s tests/governance -v`
5. `PYTHONPATH=. python3 experiments/stage25/run_verifier_fixture_suite.py`

## Full verification
- Run `experiments/stage25_2/run_adversarial_matrix.py` and `experiments/stage25_3/run_adversarial_matrix_v2.py`
- Inspect `experiments/campaign4f18/` governed pilot evidence and reconstruction.

## Trust boundaries / limits
- Independently verifiable (local): hashes, verifier fixtures, governance tests, adversarial before/after tests, ledger hash-chain/merkle.
- Requires trust: original execution environment for 4F.18 pilot run, no external checkpoint anchor, local-file HMAC key custody.
- Not externally replicated. Not RSI closure.
