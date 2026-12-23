# CAIN-42 independent forensic audit report

> **This is the authors' own run of the kit** (2026-12-23, on a busy machine), published so that it can be read without installing anything. Reading it is not verification. Run the kit yourself (`../run_audit.sh`, about 30 s) to check it.

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**

**Overall:** INTEGRITY AND RECOMPUTATION CHECKS PASSED, WITH FLAGGED SCIENTIFIC FINDINGS  
**Runtime:** 37.1 s (whole `--all` run, including the negative controls)  
**Evidence:** 10 pinned commits; 4717 git objects re-hashed; 4623 files SHA-256-checked against their manifests  
**Machine:** Intel Xeon Processor (Skylake, IBRS) (6 CPUs), 15840620 kB, Linux-7.0.0-44-generic-x86_64-with-glibc2.43, Python 3.14.4, git version 2.53.0

> A clean integrity result is not scientific validation and not replication. It shows the pinned evidence is intact and that the listed published numbers follow from the raw rows.

## Results by category

| # | Category | Result |
|---|---|---|
| 01 | Evidence package completeness | {'VERIFIED': 1} |
| 02 | SHA-256 file integrity | {'VERIFIED': 13} |
| 03 | Manifest integrity | {'VERIFIED': 1, 'FLAGGED': 1} |
| 04 | Git commit provenance | {'VERIFIED': 13} |
| 05 | Historical evidence references | {'VERIFIED': 8} |
| 06 | Experiment configuration integrity | {'VERIFIED': 4} |
| 07 | Seed accounting | {'VERIFIED': 2} |
| 08 | Raw observation completeness | {'VERIFIED': 3} |
| 09 | Exclusion and missing-data accounting | {'VERIFIED': 1} |
| 10 | Independent statistical calculations | values in independent_values (computed by ia_stats; compared in category 11) |
| 11 | Published-number agreement | {'VERIFIED': 6} |
| 12 | Hypothesis-to-evidence traceability | {'VERIFIED': 2} |
| 13 | Claim-to-protocol consistency | {'VERIFIED': 8} |
| 14 | Lineage, ledger and signature consistency | {'VERIFIED': 4} |
| 15 | Negative-control execution | {'attacks': 18, 'rejected': 18, 'missed': 0} |
| 16 | Contradiction detection | {'VERIFIED': 3, 'FLAGGED': 2} |
| 17 | Unsupported-claim detection | {'VERIFIED': 2, 'FLAGGED': 2} |
| 18 | Machine-readable report generation | {'VERIFIED': 1} |
| 19 | Human-readable report generation | {'VERIFIED': 1} |

## Integrity failures

None.

## Published-number disagreements (scientific)

None.

## Flagged scientific findings (not integrity failures)

- **C03** Stage 13 freeze manifest (written at the freeze commit 1fe732d): files it lists that changed afterwards, at the results commit 3f626d5. The manifest attests the frozen state and verifies at 1fe732d. It was not updated when these files were later edited, so at 3f626d5 their listed hashes no longer match. Frozen code and the preregistration are unchanged; this is a documentation-file finding, kept visible.
- **C17** Rerun instructions in hda1_stream_v2:CAIN42_HDA1_RSI_MISSION_2026-12-11/CAIN_REPRODUCTION_PACKAGE/reproduce.sh reference only files that exist in the published repository. An outside replicator following these instructions would hit missing files or a path on the authors' own machine. See docs/REPLICATE.md for corrected locations where the code exists elsewhere in the repository.
- **C16** RSI-SO-1 published verdict 'SECOND_ORDER_RSI_PARTIALLY_SUPPORTED' vs its own preregistered rule. The prereg defines only SUPPORTED (all conditions) and otherwise says 'report PARTIAL or NOT_SUPPORTED' without defining PARTIAL. The SUPPORTED conditions are not met (mean +0.020 < 0.04; CI lower bound -0.025 <= 0). 'PARTIALLY SUPPORTED' is therefore not derivable from the preregistered rule, and it conflicts with the programme status SECOND-ORDER RSI: NOT SUPPORTED.
- **C16** HDA repository README: claims of 'external verification' vs the status INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED. The README credits named parties with external verification. This kit cannot verify who they are, their independence or what they checked; under this kit's levels such a review is not L5 (independent replication) unless it re-ran the experiments. Its own status line also omits the SECOND-ORDER and EXTERNAL REPLICATION fields.
- **C17** Claims whose published calculations this kit does not independently reproduce (integrity-only, L1). These claims are listed as not independently recomputed; see docs/NOT_INDEPENDENTLY_REPRODUCIBLE.md for why.

## Independently recalculated

- ✔ Stage 14 C1 (collapse of genuine retention): independent recount from 384 raw generation rows equals every published point value
- ✔ Stage 14 library counterfactual: independent paired means equal published D1-D3; neither superiority nor equivalence within ±0.3 is shown (published: UNRESOLVED)
- ✔ Stage 13 G1 gate calibration: false retains under null recounted from raw null rows; exact Clopper-Pearson interval recomputed
- ✔ Stage 13 P1 (inheritance raises successful cycles) and R1 (repeatability): recomputed from per-cycle records
- ✔ RSI-SO-1 (second-order RSI vs first-order static meta): paired difference and t-CI recomputed from 40 raw rows
- ✔ Stream V2: all 18 published solve-rate comparisons recomputed from 330 raw rows; compute ratio 0.6728x recomputed

## Claims (verification level this software can award: L1 integrity, L2 recomputation; L3-L5 require people and fresh experiments)

| Claim | Level | Evidence gaps |
|---|---|---|
| S14-C1 | L2 | none for L2 |
| S14-LIB | L2 | CIs use a different bootstrap stream than the published ones (reported, not asserted). |
| S14-A5 | L1 | Needs code execution; see NOT_INDEPENDENTLY_REPRODUCIBLE.md |
| S13-G1 | L2 | per-null-run ledger entries not cross-linked |
| S13-P1R1 | L2 | independent derivation of per-cycle success |
| S13-GOV | L2 | checkpoint hash recomputation |
| S12-SO | L1 | Stage 12 statistics not recomputed |
| RSIX-LINEAGE | L1 | lineage records not recomputed |
| RSIX-SOLVER | L1 | statistics not recomputed; raw per-task scores not mapped |
| RSIX-SO | L1 | not recomputed |
| RSIX-COMPOUND | L1 | not recomputed |
| RSIX-TRANSFER | L1 | not recomputed |
| RSIX-INVENTION | L1 | not recomputed |
| S15-PROP | L1 | rev4 power simulations not independently re-run here |
| HDA1-CONF | L1 | raw HDA-1 confirmatory rows not in the audited package |
| SV2-SOLVE | L2 | Stream V2 preregistration/freeze evidence |
| HDA-SO1 | L2 | none for L2 |

## Negative controls (deliberate attacks)

| Attack | Rejected | By |
|---|---|---|
| A1 altered raw observation (object hashing on) | yes | C02; RAW; STATS |
| A1 altered raw observation (object hashing OFF) | yes | C02; C11 |
| A2 deleted evidence file | yes | C01; C02; RAW; STATS |
| A3 altered experiment configuration (hashing OFF) | yes | C02; C06 |
| A4a changed statistical threshold in the kit registry | yes | C13 |
| A4b changed statistical threshold in the evidence (hashing OFF) | yes | C02; C06; C13 |
| A5a fabricated lineage row (hashing OFF) | yes | C02; C08; C11 |
| A5b fabricated lineage checkpoint (hashing OFF) | yes | C14 |
| A6a grant altered after signing (hashing OFF) | yes | C14; C14 |
| A6b forged signature bytes (hashing OFF) | yes | C14; C14 |
| A7 changed reported statistic (hashing OFF) | yes | C11 |
| A8 inconsistent claim registry | yes | C01; C12 |
| A9 tampered historical commit reference | yes | C04; C04 |
| A11 kit modified to import a CAIN engine and run a CAIN verifier | yes | C00 |
| A12 kit file edited: kit source | yes | C20 |
| A12 kit file edited: claim statement | yes | C20 |
| A12 kit file edited: trailing space | yes | C20 |
| A10 unauthorized public status change (hashing OFF) | yes | C02; C16 |

## Not tested by this run

- Fresh experimental reproduction (L4) and independent replication (L5): require compute, people and authorization; not attempted.
- Methodology reimplementation (L3): the search engines are not reimplemented; see docs/NOT_INDEPENDENTLY_REPRODUCIBLE.md.
- Repositories outside the pinned scope: listed in registry/not_audited_repositories.json.

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**
