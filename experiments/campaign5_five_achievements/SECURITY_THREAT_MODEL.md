# Security Threat Model (Draft)

## Protected operations
- Experiment execution (dev/confirmatory), candidate promotion, generation inheritance, research-memory/evidence mutation, state transitions.

## Threats
- Direct CLI/import/subprocess bypass of auth gate.
- Missing/malformed/expired/revoked/self-issued auth.
- Replay/concurrent consumption.
- Budget/scope/hash mismatch.
- Evidence tampering / manifest mismatch.
- Compromised local key / no external custody.

## Current controls (evidenced)
- Fail-closed guard wired into 8 known runners (4F.6 audit line) — direct invocation blocked when auth missing (8/8 tests).
- HMAC gate prototype (4F.1) and boundary module (4F.3).

## Gaps (blocking)
- No universal enforcement across all entrypoints/state mutations.
- No atomic durable consumption.
- No operational external key custody/independent approval.
- No OS/process isolation.
- No independent security review.

## Status
DEV_ONLY / PARTIAL. UNIVERSAL EXECUTION ENFORCEMENT: NOT ESTABLISHED.
