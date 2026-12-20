# Governance Threat Model (Stage 1)

## Protected assets
Source, preregs, evaluation data/holdouts, generation lineage, evidence manifests, auth records/keys, promotion decisions.

## Privileged operations
Experiment execution, candidate mutation, evaluation access, promotion/inheritance, evidence writes, config/policy changes, governance changes.

## Threats
- Missing/mismatched/replayed/expired/revoked auth.
- Caller-controlled trust authority / env-path redirect (demonstrated same-privilege risk in 4F.14).
- Import-callable/subprocess bypass of CLI guards.
- Unauthorized state mutation/promotion.
- Evaluator/holdout leakage.
- Evidence tampering.
- Self-authorization/scope escalation.

## Trust assumptions (current, limited)
Same-privilege process can influence env/files; no external key custody/independent approval; SQLite WAL atomicity only under documented assumptions.

## Required controls
Operation-level auth, durable single-use consumption, fail-closed defaults, immutable evidence, separated proposal/authorization/execution/verification, rollback.
