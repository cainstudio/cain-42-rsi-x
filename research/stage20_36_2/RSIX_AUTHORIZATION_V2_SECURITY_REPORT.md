# Security of the authorization

> **Correction, 25 December 2026:** three ways around the check were open when this was written. They are closed in `11b4491`. [Report](RSIX_ALLOWED_CHECK_BYPASS_2026-12-25.md)

Stage 20.36.2 · baseline `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` · implementation `f59667d18ef52b843b17d60951a1cfb74e225eb1` · 2026-12-25

63 attack results on approvals and on what they are bound to. All were refused, and none used up the valid approval. In the race tests exactly one start won.

| Category | Attack | Expected | Observed |
|---|---|---|---|
| binding substitution | commit | refused: binding_mismatch:commit_sha | refused: binding_mismatch:commit_sha |
| binding substitution | manifest | refused: binding_mismatch:code_manifest | refused: binding_mismatch:code_manifest_sha256 |
| binding substitution | protocol hash | refused: binding_mismatch:protocol_sha256 | refused: binding_mismatch:protocol_sha256 |
| binding substitution | protocol list | refused: binding_mismatch:protocol_registry_head | refused: binding_mismatch:protocol_registry_head |
| binding substitution | ledger | refused: binding_mismatch:ledger_id | refused: binding_mismatch:ledger_id |
| binding substitution | ledger state | refused: binding_mismatch:expected_ledger_head | refused: binding_mismatch:expected_ledger_head |
| binding substitution | repository name | refused: binding_mismatch:repository | refused: binding_mismatch:repository |
| binding substitution | repository root | refused: binding_mismatch:root_commit | refused: binding_mismatch:root_commit |
| binding substitution | target arguments | refused: binding_mismatch:target | refused: binding_mismatch:target |
| binding substitution | target program | refused: binding_mismatch:target | refused: binding_mismatch:target |
| binding substitution | target path | refused: schema:token.binding.target.entrypoint | refused: schema:token.binding.target.entrypoint |
| binding substitution | absolute target | refused: schema: | refused: schema:token.binding.target.entrypoint |
| binding substitution | more compute | refused: binding_mismatch:compute_ceiling | refused: binding_mismatch:compute_ceiling |
| binding substitution | far more compute | refused: too_large_for_a_rehearsal | refused: too_large_for_a_rehearsal |
| binding substitution | dirty tree allowed | refused: schema: | refused: schema:token.binding.require_clean_worktree |
| binding substitution | campaign | refused: protocol_not_frozen | refused: protocol_not_frozen |
| binding substitution | campaign path | refused: schema: | refused: schema:token.campaign_id |
| binding substitution | action: development | refused: action_type_mismatch | refused: action_type_mismatch |
| binding substitution | action: confirmatory | refused: action_type_mismatch | refused: action_type_mismatch |
| binding substitution | action: analysis | refused: action_type_mismatch | refused: action_type_mismatch |
| binding substitution | action: adoption | refused: action_type_mismatch | refused: action_type_mismatch |
| binding substitution | action: publication | refused: action_type_mismatch | refused: action_type_mismatch |
| binding substitution | action: policy | refused: action_type_mismatch | refused: action_type_mismatch |
| binding substitution | unknown action | refused: schema: | refused: schema:token.action_type |
| binding substitution | version downgrade | refused: unknown_authorization_version | refused: unknown_authorization_version |
| binding substitution | unknown version | refused: unknown_authorization_version | refused: unknown_authorization_version |
| binding substitution | reusable token | refused: schema: | refused: schema:token.single_use |
| binding substitution | invented witness | refused: binding_mismatch:witness | refused: binding_mismatch:witness |
| authorization | missing authorization | refused | refused: FileNotFoundError: [Errno 2] No such file or directory: '<path>' |
| authorization | malformed, truncated, ambiguous, unknown or missing fields | all refused | 35 variants refused |
| authorization | changed after signing | refused: payload_hash_mismatch | refused: payload_hash_mismatch |
| authorization | forged signature | refused: signature_invalid | refused: signature_invalid |
| authorization | empty signature | refused: schema: | refused: schema:token.signature.signature_hex |
| authorization | signature of another token | refused: signature_invalid | refused: signature_invalid |
| authorization | unknown key | refused: approver_not_trusted | refused: approver_not_trusted |
| authorization | unknown key with the owner's name and key id | refused: signature_invalid | refused: signature_invalid |
| authorization | revoked key | refused: approver_key_retired_or_revoked | refused: approver_key_retired_or_revoked |
| authorization | expired | refused: expired | refused: expired |
| authorization | from the future | refused: issued_in_the_future | refused: issued_in_the_future |
| authorization | valid for too long | refused: valid_for_too_long | refused: valid_for_too_long |
| authorization | never valid | refused: valid_for_too_long | refused: valid_for_too_long |
| authorization | revoked authorization, old ledger state | refused: binding_mismatch:expected_ledger_head | refused: binding_mismatch:expected_ledger_head |
| authorization | revoked authorization, signed again for the new state | refused: authorization_revoked | refused: authorization_revoked |
| authorization | own key added to the trust file without a commit | refused | refused: file_differs_from_the_commit:governance/trust.json |
| authorization | trusted key that the protocol does not name | refused | refused: not_the_approver_named_in_the_protocol |
| authorization | key without the right for this action | refused | refused: key_may_not_approve_this_action |
| authorization | authorization revoked in the trust file | refused | refused: authorization_revoked |
| binding substitution | dirty tree: changed program | refused: file_differs_from_the_commit | refused: file_differs_from_the_commit:improver/evaluation_engine/evaluator.py |
| binding substitution | dirty tree: change hidden from git | refused: file_differs_from_the_commit | refused: file_differs_from_the_commit:improver/evaluation_engine/evaluator.py |
| binding substitution | dirty tree: planted module | refused: working_tree_not_clean | refused: working_tree_not_clean |
| binding substitution | dirty tree: planted and ignored module | refused: ignored_program_files | refused: ignored_program_files:['random.py'] |
| binding substitution | later commit | refused: binding_mismatch:commit_sha | refused: binding_mismatch:commit_sha |
| binding substitution | protocol changed after freezing | refused | refused: frozen_protocol_changed |
| binding substitution | protocol list changed | refused | refused: registry_damaged |
| authorization | second start while the first runs | refused | refused: binding_mismatch:expected_ledger_head |
| authorization | replayed authorization | refused | refused: binding_mismatch:expected_ledger_head |
| authorization | new authorization for a campaign that already ran | refused | refused: campaign_already_ran |
| authorization | reused nonce in a new authorization | refused | refused: ledger_refused:forbidden:token_new |
| authorization | reused authorization number | refused | refused: ledger_refused:forbidden:token_new |
| authorization | 2 processes use one token at the same time | one runs, the others are refused | 1 ran, 1 refused |
| authorization | 12 processes use one token at the same time | one runs, the others are refused | 1 ran, 11 refused |
| authorization | 40 simultaneous consumptions of one nonce | exactly one | 1 |
| authorization | verifier: token already used | FAIL | FAIL |

Most substitutions are signed with the real test key. They show that the binding holds even when the signature is good.

Limit: a thief of the approver's private key can approve anything that the trust file allows this key. Only revocation by a reviewed commit stops that.

AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.
