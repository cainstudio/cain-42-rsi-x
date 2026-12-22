# Dependency map: what the audit relies on, and what is public

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**

## Dependencies of the audit kit itself

| Dependency | Used for | Trust needed | Replaced by an independent implementation? |
|---|---|---|---|
| Python standard library (hashlib, json, math, random, ast, subprocess, ...) | everything | the Python runtime | n/a (third-party, not CAIN) |
| `git` binary (`cat-file --batch`, `rev-parse`, `ls-remote`) | fetching objects by id | none for content: every object is re-hashed by the kit and rejected on mismatch | object parsing, tree walking, ancestry: **yes** (`ia_git.py`) |
| GitHub | download only | none once downloaded; pins are compared with GitHub only on `--network` | n/a |
| CAIN-42 statistics (`numerics_rev4.py`, verdict code, `verify13.py`, `verify14_diag.py`, VERIFY.py) | **not used** | none | **yes**: `ia_stats.py` (incomplete beta, t, Clopper–Pearson, paired summaries, bootstrap) |
| CAIN-42 Ed25519 (`auth12.py`) | **not used** | none | **yes**: RFC 8032 verification in `ia_stats.py`, checked against RFC test vector 1 |
| CAIN-42 engines (`search12.py`, `core12.py`, `cain/ksr81r/*`, `stream_v2.py`, `second_order_rsi.py`) | **not imported, not executed** (check C00 proves it statically on every run) | none | **no**: methodology not reimplemented (L3 not achieved) |
| CAIN-generated verdicts (`SUPPORTED`, `UNRESOLVED`, `PARTIALLY_SUPPORTED`) | only as the *expected* side of a comparison, or as the object of a contradiction check | none | the kit derives its own conclusion from the data and the preregistered rule |

## Where the audit still depends on CAIN outputs (disclosed)

| Input | Why it cannot be avoided now | Effect |
|---|---|---|
| Raw rows (replay JSONL, cf14 rows, RSI-SO-1 and Stream V2 raw_rows, Stage 13 null rows) | they are what CAIN's engines produced; regenerating them needs the engines (L4) | L2 shows the published arithmetic follows from the rows, not that the rows are honest |
| Stage 13 per-cycle `successful` labels | criteria c1–c8 are evaluated inside the CAIN engine | P1/R1 are recounted from labels, not re-derived |
| Stage 13 checkpoint hashes | CAIN's checkpoint canonicalisation is not reimplemented | checkpoints are matched to ledger commitments, not recomputed |
| Stage 13 null-calibration rows | embedded in RESULTS.json, written by CAIN | counts recomputed, rows themselves trusted |

## Open-core / proprietary map (for the pinned scope)

| Component | Public? | Where | Audit limitation |
|---|---|---|---|
| Stage 11–13 search system (`core11.py`, `core12.py`, `search12.py`) | public source | cain-42-rsi-x, stage branches | not reimplemented; outsiders can read and run it themselves |
| Stage 14 diagnostics code | public source | stage14 branch | not used by the kit |
| KSR-81R engine and HDA mechanisms (`cain/ksr81r`, `cain/hda`) | public source (copied from cain-42-rsi-mission-2026-12-12) | hda1-stream-v2 repo | not reimplemented; frozen hashes checked |
| Stream V2, primitive inventor, second-order RSI code | public source | hda1-stream-v2 repo `src/` | not executed by the kit |
| Proprietary engines | none are needed for the pinned claims | — | claims elsewhere in the 1,028 unaudited repositories may depend on non-public components; **not assessed** |
| Evidence formats | documented by example | `docs/EVIDENCE_SCHEMAS.md` | schemas are inferred from the files, not from a published specification |

The kit never infers that an experiment is reproducible because adjacent code is public.

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**
