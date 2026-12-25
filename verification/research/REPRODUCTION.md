# Reproduction

## Verify integrity
```bash
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
```

## Recompute reported stats from stored artifacts
```bash
python3 verification/research/reproduce_stats.py
```

## Validate evidence registry / investor manifest bindings
```bash
python3 evidence/validate_registry.py
```

## Notes
- Uses existing stored generation/result artifacts; does not rerun experiments or generate replacement observations.
- Clean-checkout reproduction should run the same commands from a fresh clone at the pinned commit.
