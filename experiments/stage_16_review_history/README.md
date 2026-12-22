# Stage 16: verifier history

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

Runs of `../stage_16_review/verify16.py`, kept unedited, failures included.

| File | What | Result |
|---|---|---|
| `run1_local_aa1bd0d_FAIL_34of38.json` | First local run (unpublished commit "wip stage16") | FAIL 34/38. Two real documentation gaps: D8 had no labelled compute consequence; architecture L2 lacked an independent-verification requirement and L4 a leakage protection. Both were fixed in the documents. Two verifier/builder bugs: the empty-field regex split a decision label at an inner colon; evidence paths kept a trailing ";". Both were fixed in the code. No check was weakened: the empty-field rule now requires every field line to end with ":" |
