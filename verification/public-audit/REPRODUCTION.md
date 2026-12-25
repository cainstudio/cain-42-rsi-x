# Reproduction (Local)

## Environment
- Python 3.14.4 (observed)
- Linux x86_64 (observed)
- bwrap available (observed)

## Commands
```bash
cd /root/RSI-X
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
```

## Clean extraction check
A clean copy was verified by copying `/root/RSI-X` to a temp dir (excluding `__pycache__`/`.pyc`) and running the verifier + tamper tests.

## Limits
- This working copy is not a git repo; no commit/tag signature is published from here.
- External cryptographic anchor: NOT ESTABLISHED.
