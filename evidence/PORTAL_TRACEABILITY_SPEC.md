# Portal Traceability Spec

## Goal
Investor portal is a presentation layer only. Every displayed claim resolves to canonical evidence.

## Data contract
Portal consumes `evidence/investor_evidence_manifest.json` and `evidence/claim_registry.json` pinned to a specific commit.

Required per claim/card:
- claim_id
- claim_text
- claim_status
- verification_level (L0-L5)
- repo
- commit
- artifact_path
- artifact_sha256
- verification_result
- known_limitations
- link: `https://github.com/<repo>/blob/<commit>/<artifact_path>`

## UI rules
- No dashboard-only numbers. Numbers must come from manifest/registry generated from verified artifacts.
- Show verification level badge (L0-L5) and "NOT ESTABLISHED / NOT PERFORMED / BLOCKED" labels visibly.
- Clicking a claim opens the pinned GitHub artifact (commit-pinned, not branch-head).
- Stale detection: if portal snapshot commit != current release commit, show "stale evidence" banner.
- If registry validation fails, do not publish snapshot.

## Sync control
- CI/validation script `python3 evidence/validate_registry.py` must pass.
- CI rebuild/validate fails if any claim references missing/unhashed artifact or missing required binding fields.
