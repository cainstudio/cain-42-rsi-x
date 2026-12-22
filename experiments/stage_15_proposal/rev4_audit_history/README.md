# Stage 15 rev4 audit history

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

Verifier runs of `../rev4/verify15_rev4.py`, kept unedited.

| File | What | Result |
|---|---|---|
| `run1_local_758671c_PASS.json` | Local worktree at 758671c | 36/36 |
| `run2_anonymous_local_clone_758671c_PASS.json` | Fresh clone of 758671c (empty HOME, no git config, no credentials, no bytecode cache), before publication | 36/36 |
| `run3_NEGATIVE_CONTROL_X2_tampered_to_CLOSED_758671c_EXPECTED_FAIL.json` | Same clone with X2's register status edited from OPEN to CLOSED, to show the verifier detects a falsely closed blocker | 33/36 (expected failure: manifest hash, register vs record, clean tree) |
| `run4_anonymous_GITHUB_clone_ff62df4_remote_PASS.json` | Fresh anonymous clone of the published branch from GitHub at ff62df4 (parent 758671c, confirmed by the GitHub API), with `--remote` checks; independently, `sha256sum -c` OK and 35/35 raw GitHub downloads match the manifest | 40/40 |


AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED
