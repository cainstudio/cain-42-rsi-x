# CAIN-42 RSI-X — Evidence HQ (DRAFT for publication)

> **Status:** AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · BOUNDED RSI: NOT ESTABLISHED · INDEPENDENT REPLICATION: NOT ESTABLISHED
>
> This README is a local draft. Nothing here is claimed as GitHub-published until remote commit/URL is verified.

## What this is
CAIN-42 RSI-X research evidence for bounded recursive self-improvement (RSI) experiments: promotion gate, improver evolution, failure analysis, and preregistered comparison drafts. Development evidence only where labeled.

## Architecture (evidence-based labels)
- **LSD ENGINE** → discovery/invention (PROTECTED/NOT PUBLICLY ACCESSIBLE HERE; no source published in this bundle)
- **HEARTFORGE** → improver/gate evolution (local code + tests in this bundle)
- **CRYPTON** → evidence integrity manifests/hashes (local manifest verifier; not a scientific-validity oracle)
- **RSI-X** → coordination/evaluation (pgate1/LIB-1 baselines referenced; integration conceptual where not executable)

Connections shown as implemented only when artifact/executable evidence exists.

## Current results (honest)
| Item | Result | Classification |
|---|---|---|
| Promotion gate v2 tests | 19/19 PASS | local test evidence |
| Gate improver v1 tests | 10/10 PASS | local test evidence |
| Gate improver v2 tests | 15/15 PASS | local test evidence |
| Phase 1/2/3 manifests | ok (n=17/7/5) | integrity verified locally |
| LIB-1 retrospective gate decision | REJECT (expected) | development evidence |
| PGATE1 pilot tol_0.0/0.10/0.25/1e9 | ALL REJECT | DEVELOPMENT_ONLY_NOT_CONFIRMATORY |
| v1 vs v2 dev harness (known failures) | dev signal only | DEVELOPMENT_ONLY_NOT_CONFIRMATORY |
| IMPROVER-CMP-1 | DRAFT_NOT_FROZEN | prereg draft only |

## Key negative findings (preserved)
- LIB-1: inheritance specific/useful but compute-explained; negative transfer; compounding negative.
- PGATE1 pilot: fails matched-compute superiority and unseen transfer; no cache/memorization superiority.
- v2 M2 transfer-first: neutral on existing 4-decision set (honest).

## Quick verification (local bundle)
```sh
python3 -I -B rsix_evolution_2026-12-20/code/test_promotion_gate_v2.py
python3 -I -B rsix_evolution_2026-12-20/code/test_gate_improver.py
python3 -I -B rsix_evolution_2026-12-20_phase2/tests/test_gate_improver_v2.py
python3 -I -B rsix_evolution_2026-12-20/code/verify_evidence.py rsix_evolution_2026-12-20/evidence/manifests/manifest.json
python3 -I -B rsix_evolution_2026-12-20/code/verify_evidence.py rsix_evolution_2026-12-20_phase2/manifests/manifest.json
python3 -I -B rsix_evolution_2026-12-20/code/verify_evidence.py rsix_evolution_2026-12-20_phase3/manifests/manifest.json
```

## Evidence registry
See `evidence_registry/RSI_EVIDENCE_REGISTRY.json`.

## Blockers
- GitHub publication blocked: no rotated least-privilege credential outside chat.
- LSD protected IP: not local/publishable here.
- IMPROVER-CMP-1 confirmatory: not ready (needs frozen prereg, unseen candidate pool, disjoint seeds, compute budget).

## Verdict
BOUNDED RSI: NOT ESTABLISHED. No upgrade from tests/docs/dev harness.
