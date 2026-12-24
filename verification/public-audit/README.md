# RSI-X Public Audit Package (Local)

This package documents the hardened RSI-X software loop in this working copy.

## What this is
- A local, evidence-backed audit package for the hardened RSI-X loop.
- Includes verifier results, tamper results, sandbox/isolation notes, and reproduction commands.

## What this is NOT
- Not an external cryptographic attestation.
- Not a GitHub-published signed release (this working copy is not a git repo).
- Not proof of scientific RSI, AGI, or Level E.

## Quick verify
```bash
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
```

## Key status
- Offline verifier: PASS (see `verification_results.json`)
- Tamper tests: PASS (5 cases, see `verification_results.json`)
- OS worker isolation: bwrap+rlimits+env stripping when available (see `SANDBOX_ASSURANCE.md`)
- External cryptographic anchor: NOT ESTABLISHED
- GitHub publication from this working copy: NOT PERFORMED
