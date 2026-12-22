# Stage 16: verifier history

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

Runs of `../stage_16_review/verify16.py`, kept unedited, failures included.

| File | What | Result |
|---|---|---|
| `run1_local_aa1bd0d_FAIL_34of38.json` | First local run (unpublished commit "wip stage16") | FAIL 34/38. Two real documentation gaps: D8 had no labelled compute consequence; architecture L2 lacked an independent-verification requirement and L4 a leakage protection. Both were fixed in the documents. Two verifier/builder bugs: the empty-field regex split a decision label at an inner colon; evidence paths kept a trailing ";". Both were fixed in the code. No check was weakened: the empty-field rule now requires every field line to end with ":" |
| `run2_local_192ec3f_PASS.json` | Local, after the fixes | 38/38 |
| `run3_anonymous_local_clone_192ec3f_PASS.json` | Fresh clone before publication (empty HOME, no git config, no credentials, no bytecode cache) | 38/38 |
| `run4_NEGATIVE_CONTROL_prefilled_operator_decision_and_fake_signature_192ec3f_EXPECTED_FAIL.json` | D1 decision prefilled as "default selected by authors" and a fake signature | 35/38 (expected: manifest, empty-field rule, clean tree) |
| `run5_NEGATIVE_CONTROL_X2_set_CLOSED_in_matrix_192ec3f_EXPECTED_FAIL.json` | X2 status tampered to CLOSED in the traceability JSON | 34/38 (expected: manifest, regeneration, rev4-record agreement, clean tree) |

The post-publication anonymous GitHub-clone run (with `--remote`) is kept outside the published commit, so the verified head is the final head.

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED
