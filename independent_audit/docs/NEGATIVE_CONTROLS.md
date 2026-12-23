# Negative controls (deliberate attacks)

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**

Every `--all` run executes these attacks on in-memory copies of the evidence (the files on disk are never modified) and fails the run (check C15) if any attack is not rejected.
Most attacks run with git-object hashing **switched off**. Object hashing alone would catch every byte change, so switching it off shows that the content-level checks (manifests, recomputation, signatures, ledgers, registry validation) also catch the attack. This is the situation of an auditor working from a plain file download.

Result: **18 of 18 attacks rejected** (23 December 2026). The benchmark run of 22 December had 15 attacks and rejected all 15.

An outside audit on 22 December found that edits to the kit's own files were not noticed. The three A12 attacks and checks C20 to C23 were added for that.

| Attack | Mechanism | Expected | Rejected by |
|---|---|---|---|
| A1 altered raw observation (object hashing on) | one late Stage 14 generation rewritten as a genuine retain | object hash mismatch; with hashing off: SHA-256 manifest mismatch and recount no longer equals published values | C02; RAW; STATS |
| A1 altered raw observation (object hashing OFF) | one late Stage 14 generation rewritten as a genuine retain | object hash mismatch; with hashing off: SHA-256 manifest mismatch and recount no longer equals published values | C02; C11 |
| A2 deleted evidence file | Stage 14 cf14_rows.jsonl removed | missing-file failures | C01; C02; RAW; STATS |
| A3 altered experiment configuration (hashing OFF) | Stage 13 frozen prereg edited | prereg hash no longer equals the hash in RESULTS and the signed grant | C02; C06 |
| A4a changed statistical threshold in the kit registry | SESOI for RSI-SO-1 set to 0.01 in registry/protocol.json | registry threshold disagrees with the preregistration | C13 |
| A4b changed statistical threshold in the evidence (hashing OFF) | SESOI edited inside the RSI-SO-1 preregistration | prereg hash mismatch and registry disagreement | C02; C06; C13 |
| A5a fabricated lineage row (hashing OFF) | an extra Stage 14 lineage (rep 99) appended | lineage count and manifest mismatch | C02; C08; C11 |
| A5b fabricated lineage checkpoint (hashing OFF) | Stage 13 checkpoint hash replaced | ledger commitment and predecessor link mismatch | C14 |
| A6a grant altered after signing (hashing OFF) | budget in the signed Stage 13 grant multiplied by 10 | Ed25519 verification fails | C14 |
| A6b forged signature bytes (hashing OFF) | last byte of the Ed25519 signature changed | Ed25519 verification fails | C14 |
| A7 changed reported statistic (hashing OFF) | published RSI-SO-1 mean difference changed 0.02 -> 0.05 | recomputation disagrees with the published number | C11 |
| A8 inconsistent claim registry | a claim promoted to L5; another pointed at a nonexistent file | registry validation and completeness failures | C01; C12 |
| A9 tampered historical commit reference | Stage 14 pin replaced by its parent commit | recorded parent/subject mismatch and evidence differences | C04 |
| A11 kit modified to import a CAIN engine and run a CAIN verifier | extra module importing search12 and spawning verify13.py | kit-independence check fails | C00 |
| A10 unauthorized public status change (hashing OFF) | the word NOT removed from the second-order field of the main README status line | status check and manifest fail | C02; C16 |
| A12 kit file edited: kit source | a line added to `ia_stats.py` in a copy of the kit | kit self-check fails | C20 |
| A12 kit file edited: claim statement | `registry/claims.json` changed in a copy | kit self-check fails | C20 |
| A12 kit file edited: trailing space | one space added to `AUDITOR_README.md` in a copy | kit self-check fails | C20 |

**Not covered.** Someone who edits the kit and also rebuilds its hash list and commits the result is caught only if you pass `--expect-commit` (or `KIT_COMMIT`) with a commit id from outside this repository. An attacker who controls the evidence *and* this kit's registry (pins) can substitute a consistent forgery. The defence is to compare the pins with GitHub (`--network`) and with the commit ids in the project's published reports, and to read the kit source. The kit cannot detect raw rows that were fabricated before publication but are internally consistent; only fresh reproduction (L4) or independent replication (L5) can.

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**
