# Holdout threat model

**Protected:** task labels (hidden qualities), generation salt, observation keys, access log.
**Trusted:** local root, the kernel, OpenSSL, Python, the authority key holder.
**Not trusted:** candidate generator, candidate code, and any single evaluator role acting outside its permissions.

| Threat | Defence | Test | What remains |
|---|---|---|---|
| Read or edit store files | Separate uid, mode 0700; dataset checked against the logged manifest at start | A01, A02 | Root; refused file reads are not logged |
| Regenerate tasks from a known salt | 256-bit random salt, created and kept by the custodian | A01, A24 | Task *generator* is public, so the distribution is known |
| Guess labels from commitments | Random nonce in every leaf | A01 | none known |
| Unauthorized or altered request | Peer uid check, signed grant bound to exact hashes | A03, A07 | Theft of the authority key |
| Expired, revoked or replayed grant | Checked at open and on each call; consumption logged before use | A04, A05, A06 | Host clock is trusted |
| Path traversal, links, extra operations | No paths in the protocol; allow-lists; no-follow opens with owner check | A16 | none known |
| Cache and temporary files | Labels never written outside the store; candidate sees empty mounts it cannot write to; core dumps off | A20 | Swap is not controlled |
| Backup exposure or rollback | Encrypted and authenticated; stale log rejected against the witness | A23 | Backup key is on the same host |
| Log tampering | Hash chain plus witness | A18 | Root can rewrite both |
| Learning from repeated sessions | Session cap per split; no score reaches the generator | A15, A17 | An operator can discard a deployment and reseal |
| Early release | Release needs an exhausted split, a signed analysis and a grant | A22 | none known |
| Log flooding | Per-uid cap on logged refusals | not tested | Refusals beyond the cap are only sampled |

All historical "sealed" suites in this repository used salts written in public source files, so anyone can regenerate their labels. They must not be reused as confirmatory holdouts.
