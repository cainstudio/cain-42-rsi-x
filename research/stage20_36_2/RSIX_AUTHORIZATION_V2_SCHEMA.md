# Authorization, protocol and receipt, version 2

Stage 20.36.2 · baseline `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` · implementation `f59667d18ef52b843b17d60951a1cfb74e225eb1` · 2026-12-25

Formal schemas: `governance/schemas/rsix.campaign_authorization.v2.schema.json`, `...campaign_receipt.v2...`, `...campaign_protocol.v2...`. Every field is required, unknown fields are refused, duplicate names and NaN are refused.

| Field of the approval | What it fixes |
|---|---|
| `schema` | version; anything but v2 is refused |
| `campaign_id`, `binding.protocol_sha256`, `binding.protocol_registry_head` | the frozen protocol |
| `action_type` | seven known words; only three start a program, and each only its own kind of protocol |
| `binding.repository`, `root_commit`, `commit_sha`, `require_clean_worktree` | repository and exact commit; file contents are compared, git marks are not trusted |
| `binding.code_manifest_sha256` | hash over all files of the commit |
| `binding.target` | program and arguments |
| `binding.compute_ceiling` | task runs and seconds |
| `binding.ledger_id`, `expected_ledger_head` | which ledger, in which state |
| `binding.witness` | witness and key; required for development and confirmatory runs |
| `nonce`, `authorization_id`, `single_use` | one use |
| `approver` | name and key hash; must be the approver named in the protocol |
| `validity` | at most 24 hours, at most 5 seconds of clock difference |
| `payload_sha256`, `signature` | Ed25519 over the text `rsix.campaign_authorization.v2:<hash>` |

The signature covers sorted, compact JSON of all fields except `payload_sha256` and `signature`.

The receipt repeats the whole binding and adds the ledger head after the start, the witness entry, times, end state, exit code, task runs, `rename_delta`, hashes of all written files and of the output, and fixed status labels. It states that a witness on another host is NOT VERIFIED.

There is no path from version 1 to version 2. An old approval is refused, also when it carries a valid signature.

AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.
