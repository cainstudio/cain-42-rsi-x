# Reproduction / Verification (this increment)

## Environment
- Python 3.12+ (stdlib-only; pytest required for new tests)
- Linux recommended for bwrap/seccomp checks
- `bwrap` and `libseccomp` optional but required for hardened OS isolation path

## Fresh-clone verification
```bash
git clone https://github.com/cainstudio/cain-42-rsi-x
cd cain-42-rsi-x
git checkout <commit>
python3 -m pytest -q tests/receipts tests/adversarial tests/isolation tests/governance
python3 verification/receipt_verifier.py --help  # CLI smoke (optional)
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
```

## Expected
- New tests pass.
- Offline verifier returns `"ok": true`.
- Tamper tests return `"ok": true`.

## Notes
- This verifies in-repo evidence consistency and local receipt/sandbox behavior.
- It does NOT prove external trust-anchor signing, CAIN/MCPGate governance, host compromise resistance, or independent scientific replication.
