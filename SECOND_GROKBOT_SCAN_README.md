# CAIN-42 RSI-X second-scan evidence

> Written before the second audit and kept as a record. The current answer to that audit is [THIRD_SCAN_README.md](THIRD_SCAN_README.md).

**Recommendation: NOT READY.** The current public research checkout is reproducible in the narrow scopes below. This branch adds code and regression tests, but has not been published; neither the prior attestation's provenance nor production enforcement is established. This report is not an external attestation.

- Canonical: <https://github.com/cainstudio/cain-42-rsi-x>. Observed `main`: `ed055ab317eed715204a4d91eb30a934d668e0c8`. Audit preparation branch: `audit/second-grokbot-scan` (local only at preparation time). Verify the actual branch with `git rev-parse HEAD`; the packet does not contain its own commit hash.
- [Public release inventory](PUBLIC_RELEASE_INVENTORY.md) distinguishes GitHub releases, public source-only projects and frozen candidates. [Remediation matrix](PREVIOUS_FINDINGS_REMEDIATION_MATRIX.md) and [verification results](SECURITY_VERIFICATION_RESULTS.md) separate public checks from Stage 25.65 local-only evidence. [Blockers](REMAINING_BLOCKERS.md) list what is still required.

## Trust and review scope

The public RSI-X research runners generate policies, mechanism candidates and evidence. The new read-only verifier consumes a reviewer-pinned manifest and compares the eleven generation snapshots to their recorded parents and adopted configuration. The manifest is a content pin, not a signature, freshness witness, production decision or proof of experimental causality. Review the pin independently; do not derive trust from an archive under review. Companions publish separate packages: Gate authorizes decisions, Budget Guard checks counters, Firewall classifies text, Keystone provides a test and patch boundary, Evidence Core records evidence and MCPGate guards registered proxy effects. Source claims and passing fixture tests in one package do not establish another package's behavior or a deployed integration. Stage 25.65 used shared SQLite and fixture effects; deployment authorization, connector scope, external observers and authority replication were not established there.

## Reproduce from an authorized checkout of this branch

Validated with Linux, Git, Bash, curl, Python 3.14.4 and pytest 9.1.1 (needed only for companion test suites). Use a new private disk-backed directory and credentials-free environment. No live model or deployment access is needed for these steps.

```sh
sha256sum --strict -c EVIDENCE_MANIFEST.sha256
export PYTHONDONTWRITEBYTECODE=1
export TMPDIR="$PRIVATE_DISK_WORK"
bash quick_verify.sh
python3 -B -m unittest discover -s verification -p test_verify_release.py -v
python3 -B verification/verify_companion_assets.py --workspace "$TMPDIR/companion-replay"
```

For each packaged companion clone created by the last command, run from its `source/` directory:

```sh
PYTHONPATH=src PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
  python3 -B -m pytest -q -p no:cacheprovider --junitxml="$NEW_JUNIT_FILE" tests
```

For Compounding v1.0.0, use a **disposable** checkout of the exact tag commit in the inventory; cwd must be its root. The scripts write newly generated artifacts.

```sh
PYTHONPATH=. python3 -B repro/ksr46_nonstationary.py
PYTHONPATH=. python3 -B repro/ksr47_hmm.py
PYTHONPATH=. python3 -B repro/ksr52_corpus_synthesis.py
```

For the scoped Grid2D replay, clone [the public RSE-3 study](https://github.com/cainstudio/cain42-rse-3-inverse-cv-study), check out the inventory pin in a disposable copy, then:

```sh
(cd "$RSE3_CHECKOUT" && sha256sum --strict -c SHA256SUMS && python3 -B verifier/verify_rse3_offline.py)
python3 -B verification/replay_rse3_grid.py --rse3 "$RSE3_CHECKOUT"
```

Independently verify these precise claims: the published module trees match their tagged source; all eleven RSI-X stored policy transitions agree with the recorded snapshots; the pinned RSE-3 artifact reproduces 880/880 stored Grid2D correctness labels; the Superorganism v7 current manifest passes at its stated commit; and the MCPGate stable tag still has a release-version assertion failure. Check the original adverse transcript separately if the auditor can authenticate it. Do not equate any of these claims with reproduction of the original campaign, production effects, independent scientific replication or signed external attestation.
