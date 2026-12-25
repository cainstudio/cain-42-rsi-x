# Standalone verifier

Stage 20.36.2 · baseline `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` · implementation `f59667d18ef52b843b17d60951a1cfb74e225eb1` · 2026-12-25

`verification/campaign_receipt_verifier.py`: Python standard library, git and openssl. It runs from a copy outside the repository, and has its own list of fields. A test compares that list with the schemas.

It recomputes hashes, both signatures, the file list of the commit, the protocol hash, the ledger's chain, one start and one end per approval, times, limits, revocation and the written files. It ignores success messages.

**PASS** (0): everything checked. **FAIL** (1): something contradicts. **INDETERMINATE** (2): nothing contradicts, but evidence is missing; the output names it. Missing evidence never gives PASS.

| Attack | Expected | Observed |
|---|---|---|
| witness: not configured | refused: witness_needed | refused: witness_needed |
| witness: another key | refused: witness_signature_invalid | refused: witness_signature_invalid |
| witness: does not answer | refused: refused:  | refused: witness_unavailable |
| witness: does not exist | refused: witness_unavailable | refused: witness_unavailable |
| token that drops the required witness | refused | refused: binding_mismatch:witness |
| witness disappears after the token was used | nothing runs, INTERRUPTED, verifier INDETERMINATE | not_started:witness_unavailable; INDETERMINATE |
| receipt corruption: every field, with and without a new hash | FAIL | 365 changed receipts, none accepted |
| verifier: ledger truncation | FAIL | FAIL |
| verifier: tokens missing | FAIL | FAIL |
| verifier: token doubled | FAIL | FAIL |
| verifier: event changed | FAIL | FAIL |
| verifier: head changed | FAIL | FAIL |
| verifier: events exchanged | FAIL | FAIL |
| verifier: approver key revoked | FAIL | FAIL |
| verifier: no approver | FAIL | FAIL |
| verifier: no witness | FAIL | FAIL |
| verifier: another repository | FAIL | FAIL |
| verifier: authorization revoked | FAIL | FAIL |
| written file changed later | FAIL | FAIL |
| receipt truncation | FAIL | 4 lengths, all FAIL |
| success message instead of a receipt | FAIL | {'result': 'FAIL', 'checked': 'receipt', 'why': 'fields:receipt'} |
| receipt of another campaign | FAIL | another_protocol |
| receipt with the approval of another campaign | FAIL | another_protocol |
| verifier without: trust | INDETERMINATE | INDETERMINATE |
| verifier without: repo | INDETERMINATE | INDETERMINATE |
| verifier without: protocol | INDETERMINATE | INDETERMINATE |
| verifier without: export | INDETERMINATE | INDETERMINATE |
| verifier without: files | INDETERMINATE | INDETERMINATE |
| verifier without: witness_log | INDETERMINATE | INDETERMINATE |
| witness has not seen the end | INDETERMINATE | ['witness-log: the witness has not seen the end'] |
| witness signature forged | FAIL | witness_signature |

## What it cannot show

- That the numbers are right. Only repeating the run shows that.
- That the program really ran and the files were not made by hand on the same machine.
- That approver and witness are different people or machines.
- That nothing else ran without a receipt.
- That a ledger never shown to the witness was not replaced.

AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.
