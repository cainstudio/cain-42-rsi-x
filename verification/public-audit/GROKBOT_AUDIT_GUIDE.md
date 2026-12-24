# RSI-X independent audit — review candidate, not a certification

Audit the exact Git revision containing this guide from `https://github.com/cainstudio/cain-42-rsi-x`, not a mutable default branch. The support baseline and exact public historical review commit are in [baseline inventory](../stage20_16/BASELINE_INVENTORY.json). There is no signed release tag. The historical base fails a mandatory legacy gate and this is not an approved production release.

```sh
git rev-parse HEAD
(cd verification/public-audit && sha256sum --strict -c SHA256SUMS.txt)
git fetch --no-tags origin refs/heads/stage20-11-recovery-review:refs/remotes/origin/stage20-11-recovery-review
observed=$(git rev-parse refs/remotes/origin/stage20-11-recovery-review)
python3 -IB verification/evidence_registry/build_snapshot.py --observed-source "$observed" --require-current
python3 -IB research/validate_catalog.py
python3 -IB verification/verify_lineage.py --root .
python3 -B -m unittest -v verification.evidence_registry.test_snapshot verification.test_defensive_controls
python3 -IB verification/offline_verifier.py --root .
python3 -IB verification/tamper_tests/tamper_test.py --root .
```

Use an isolated, trusted Linux x86-64 Debian-family test host with system Python, Bubblewrap, libseccomp and local permission to drop to UID/GID 65534. The last two historical commands are expected to return nonzero until reviewed source-versus-manifest drift is resolved without rewriting history. Worker checks must not be interpreted as process, CPU and memory exhaustion payload testing. Examine fixtures, intended boundary, metadata and real observed behavior independently; recheck candidate, grant, evaluation, and adoption identities and verify whether integration evidence actually exists for CAIN, MCPGate, ClawX and the portal.

Report PASS, QUALIFIED PASS, PARTIAL, NOT VERIFIED, or FAIL separately by boundary and exact commit. Do not equate public publication with receipt authenticity, production deployment, external security certification, or scientific replication. Record discrepancies and unmet trust assumptions before recommending any release.
