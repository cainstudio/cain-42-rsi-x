# Threat Model

## In-scope threats
- Malicious/buggy invented candidate code attempting filesystem/env/network/process escape.
- Resource exhaustion (CPU/memory/output) by candidate code.
- Candidate/adoption substitution or lineage tampering.
- Evidence tampering (stale checksums, regenerated checksums with semantic inconsistency, unsafe code injection).
- Silent fallback to unsafe execution.

## Out of scope / residual
- Fully compromised host OS/kernel/container runtime.
- Attacker with arbitrary control over the entire evidence package and ability to produce a fully consistent forgery plus external trust anchors (no external signature/transparency anchor configured).
- Side-channel leakage beyond process boundary.
- Scientific validity of RSI claims (separate concern; not established).

## Assumptions
- Python runtime and OS primitives behave as documented.
- bwrap/rlimits available as observed in environment (see results).
- Verifier and runner source are reviewed as trusted code (but verifier checks artifacts semantically).
