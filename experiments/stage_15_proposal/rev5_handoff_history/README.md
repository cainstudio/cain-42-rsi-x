# Stage 15 rev5 handoff: verifier history

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

Runs of `../rev5_handoff/verify15_rev5.py`, kept unedited, failures included.

| File | What | Result |
|---|---|---|
| `run1_local_FAIL_34of35_unresolved_references.json` | First local run (unpublished commit 'wip') | FAIL 34/35: three backticked references in the handoff's version table did not resolve (`.../rev3/...` shorthand; bare `core12.py`). Fixed in the handoff text only; no check was changed |
| `run2_local_1dfcb21_PASS.json` | Local, after the fix | 35/35 |
| `run3_anonymous_local_clone_1dfcb21_PASS.json` | Fresh clone of 1dfcb21 before publication (empty HOME, no git config, no credentials, no bytecode cache) | 35/35 |
| `run4_NEGATIVE_CONTROL_fake_operator_signature_1dfcb21_EXPECTED_FAIL.json` | Same clone with a fake operator signature written into the docket, to show the verifier rejects a fabricated approval | 32/35 (expected: manifest hash, empty-signature check, clean tree) |

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED
