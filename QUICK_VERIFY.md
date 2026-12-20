# Quick Verify (RSI-X)

Purpose: fast local integrity/recompute checks on a clean checkout.  
**Not** scientific validation. **Not** external replication. **Not** a claim of RSI proof.

## Command
```bash
./quick_verify.sh
```

## What it runs (actual)
- `python3 verification/offline_verifier.py --root .` (manifest/structure/integrity checks)
- `python3 verification/tamper_tests/tamper_test.py --root .` (tamper detection)
- `python3 experiments/higher_order_protocol_2026-12-20/independent_eval.py` (recompute from raw protocol artifacts)

## Output
Prints per-check PASS/FAIL, elapsed ms, commit, and a final verdict.  
`VERDICT=PASS` means only these specific checks passed.

## Measured timing (this environment)
Measured on 2026-12-20 (Linux container, Python 3.14, warm cache, local files): **~1775 ms total** (offline_verifier ~1142 ms, tamper_test ~499 ms, independent_recompute ~134 ms). Your timing will vary by machine/cache.
