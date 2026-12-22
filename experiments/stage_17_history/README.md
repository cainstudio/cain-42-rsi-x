# Stage 17: verifier history

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

| File | What | Result |
|---|---|---|
| `run1_local_7043726_FAIL_31of32.json` | First local run (unpublished commit "wip stage17") | FAIL 31/32. The "no positive status claim" check found `SECOND-ORDER RSI: SUPPORTED` in `independent_audit/docs/NEGATIVE_CONTROLS.md`, where it quoted the forged string used by attack A10. The wording was changed to describe the forgery without reproducing it. The check was not changed |
| `run2_local_a7dbbbc_PASS_32of32.json` | Local, after the fix | 32/32 |
| `run3_anonymous_local_clone_a7dbbbc_PASS_32of32.json` | Fresh clone (empty HOME, no git config, no credentials, no bytecode) | 32/32 |
| `run4_negative_controls_NC1_NC6_a7dbbbc_ALL_REJECTED.json` | Six forgeries: fabricated reviewer approval, fake operator signature, false blocker closure, status change, unauthorized contact by CAIN-42, claim promoted to L4 | each rejected by a content check (27/32 or 28/32), not only by the clean-tree or manifest checks |

| `run5_github_e09f8ef_remote_FAIL_43of44_diag_branch_moved_to_a014527.json` | Anonymous GitHub clone of e09f8ef with `--remote`, after the diagnosis branch addendum | FAIL 43/44: the diagnosis-branch pin (`b2748e3`) no longer matched. That is the expected result; the pin was updated to `a014527` in the next commit |

The post-publication anonymous GitHub-clone run (`--remote`) is kept outside the published commit.

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED
