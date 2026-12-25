# Approval, receipt, ledger, witness

Formal schemas: [approval](schemas/rsix.campaign_authorization.v2.schema.json), [protocol](schemas/rsix.campaign_protocol.v2.schema.json), [receipt](schemas/rsix.campaign_receipt.v2.schema.json). They are exact copies from `c2414c1`. Every field is required, unknown fields are refused, and so are duplicate names and NaN.

**Canonical form:** JSON with sorted names, no spaces, UTF-8. All hashes are SHA-256.

## Approval
| Part | Fixes |
|---|---|
| `binding.repository`, `root_commit`, `commit_sha` | repository and commit |
| `binding.code_manifest_sha256` | hash over the hashes of all files in the commit |
| `binding.protocol_sha256`, `protocol_registry_head` | frozen protocol and the list it stands in |
| `action_type`, `binding.target` | what may run, with which arguments |
| `binding.compute_ceiling` | task runs and seconds |
| `binding.ledger_id`, `expected_ledger_head` | which ledger, in which state |
| `binding.witness` | which witness must confirm |
| `nonce`, `authorization_id`, `single_use`, `validity` | one use, at most 24 hours |
| `approver`, `payload_sha256`, `signature` | Ed25519 over `rsix.campaign_authorization.v2:<payload hash>` |

## Ledger
Each event holds its number, the hash of the one before, and its content: hash = SHA-256(previous hash + content). Events: CREATE, START, FINISH, REVOKE. Using up the approval and START are one transaction.

## Receipt
Repeats the whole binding and adds the ledger head after the start, the witness's entry, times, end state, exit code, work used, and hashes of every written file and of the output. Its own hash is recorded in the FINISH event. **The receipt itself carries no signature.** It is protected by the ledger, whose state the witness signs.

End states: COMPLETED, FAILED, INTERRUPTED, UNKNOWN. UNKNOWN is never success.

## Witness
Signs number, previous entry, time, ledger, position and head. It refuses a history that does not continue the one it saw. It approves nothing.

## Verdicts
PASS (0): everything was checked. FAIL (1): something contradicts. INDETERMINATE (2): evidence is missing, and the answer says which.

## Not in the receipt
Versions of Python, git, openssl and system packages; proof that approver and witness are different people; proof that the numbers are right.
