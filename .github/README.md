# CAIN-42 RSI-X — second-scan source checkout

This branch contains the research source, all 11 generations (`G0`–`G10`), policy and mechanism snapshots, verifier, fixtures, and audit evidence. It is not a standalone RSI-X engine release. See the [original research README](../README.md), [second-scan report](../SECOND_GROKBOT_SCAN_README.md), [remediation matrix](../PREVIOUS_FINDINGS_REMEDIATION_MATRIX.md), and [limitations](../REMAINING_BLOCKERS.md).

Once GitHub advertises the branch, clone it without credentials or sparse checkout:

```sh
GIT_TERMINAL_PROMPT=0 git -c credential.helper= clone \
  --single-branch --branch audit/second-grokbot-scan \
  https://github.com/cainstudio/cain-42-rsi-x.git
cd cain-42-rsi-x
git rev-parse HEAD
git ls-tree -r --name-only HEAD
git ls-tree -d --name-only HEAD:generations
sha256sum --strict -c EVIDENCE_MANIFEST.sha256
bash quick_verify.sh
python3 -B -m unittest discover -s verification -p test_verify_release.py -v
```

Compare `HEAD` with the publication receipt. The [evidence manifest](../EVIDENCE_MANIFEST.sha256) should report **87 matching files**, quick verification should report **4 passed, 0 failed**, and the regression suite should report **5 passed**. The preserved MCPGate **v0.2.0 tag** result is separate: **33 passed, 1 failed** because the tagged test expects `0.2.0rc1`. The executable and package metadata say `0.2.0`; [MCPGate's later public main](https://github.com/cainstudio/cain42-mcpgate-core/blob/2b224f61205adc5bb2df675a14cbf7a1176e5b02/tests/test_cli.py) corrects the expectation without changing the historical tag.

Inspect [`generations/`](../generations) and run the read-only verifier with an independently obtained pin. The expected published research manifest for this checkout is `ac38875528894dc46880aa0753ca4dac760bc8b5610cd76e298219bd713a26f0`.

```sh
python3 -B verification/verify_release.py \
  --manifest-sha256 ac38875528894dc46880aa0753ca4dac760bc8b5610cd76e298219bd713a26f0
```

Expect 369 verified entries and 11 verified policy generations. The regression suite checks that the verifier rejects a wrong pin, non-finite numeric artifacts and inconsistent policy snapshots.

The original RSE-3 and Superorganism data remain in their public upstream repositories, pinned below rather than copied into the RSI-X repository. Run these commands from the RSI-X directory with a private disk-backed work directory in `PRIVATE_WORK`:

```sh
git clone https://github.com/cainstudio/cain42-rse-3-inverse-cv-study.git "$PRIVATE_WORK/rse3"
git -C "$PRIVATE_WORK/rse3" checkout --detach 2985542a12c2ba4db7b94338df5a2a8884082d55
(cd "$PRIVATE_WORK/rse3" && sha256sum --strict -c SHA256SUMS && python3 -B verifier/verify_rse3_offline.py)
python3 -B verification/replay_rse3_grid.py --rse3 "$PRIVATE_WORK/rse3"

git clone https://github.com/cainstudio/cain42-superorganism-v7-recursive-evolution.git "$PRIVATE_WORK/superorganism-v7"
git -C "$PRIVATE_WORK/superorganism-v7" checkout --detach 54e996dd95f344f3448f94c522e35de928b97ece
(cd "$PRIVATE_WORK/superorganism-v7" && sha256sum --strict -c MANIFEST.sha256)
```

Expect **18/18** published RSE-3 offline checks, **880 Grid2D rows with zero mismatches** from the separate replay, and **65** matching Superorganism v7 manifest entries. These results validate the pinned public inputs, not the original auditor's input set or any production run. Compare the [recorded adverse findings](../PREVIOUS_FINDINGS_REMEDIATION_MATRIX.md) to the auditor's original attestation only after independently authenticating it.
