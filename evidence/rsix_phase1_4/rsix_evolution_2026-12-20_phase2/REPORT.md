# RSI-X Evolution Phase 2 (Local, 2026-12-20)

**Baseline preserved:** `/root/la-rsix-2026-12-18/30_new_evidence/rsix_evolution_2026-12-20/` (reverified: gate v2 tests PASS, improver v1 tests PASS, manifest OK n=17). No historical results modified.

## Verdicts (unchanged by this phase)
- TASK IMPROVEMENT: NOT ESTABLISHED
- IMPROVER IMPROVEMENT: NOT ESTABLISHED (dev-only signal on known failures; not confirmatory)
- RECURSIVE IMPROVEMENT: NOT ESTABLISHED
- TRANSFER: NOT ESTABLISHED
- INDEPENDENT REPLICATION: NOT ESTABLISHED
- BOUNDED RSI: NOT ESTABLISHED

## 1. PGATE1 failure analysis (all 4 tol variants)
Source: `../rsix_evolution_2026-12-20/evidence/decisions/pgate1_tol_*_decision.json` + pgate1 pilot ANALYSIS.json.

All variants REJECTED. Root causes (no safety thresholds loosened):
- **RC1 (A, candidate deficiency):** P1 matched-compute superiority fails for all tol variants (means -0.02 to -0.16, p_boot ~1.0). Candidate does not beat equal-compute plain search.
- **RC2 (A, candidate deficiency):** P5 unseen transfer NI fails strongly (means ~ -0.19 to -0.28, LCB far below -0.05). Negative transfer.
- **RC3 (A, candidate deficiency):** S1 cache/memorization superiority not significant (p_boot ~0.09-0.13). No abstraction advantage.
- **RC4 (D, missing evidence):** Pilot had no verifier/tamper/rerun bundle; gate correctly fail-closed.
- **RC5 (C/G):** n=10 pilot underpowered for confirmatory claims, but effect direction is adverse.
- **RC6 (G, improver limitation):** Current gate filters candidates but does not improve search allocation/representation; it cannot turn a negative-transfer candidate into a promotable one.

Classification: A=performance deficiency (dominant), D=missing evidence (expected for pilot), C=power (secondary), G=improver limitation. No E implementation defect found in gate; no F calibration issue justifying threshold loosening.

Artifacts: `failure_analysis/pgate1_failure_taxonomy.json`, `failure_analysis/PGATE1_FAILURE_ANALYSIS.md`.

## 2. Improver evolution (actual code changes)
New: `code/gate_improver_v2.py` (v1 preserved untouched in phase 1 package).
Three distinct mechanisms:
- **M1 FailureMemory**: records failure signatures; blocks repeated candidate classes on known structural failures (prevents wasted budget).
- **M2 TransferFirstSelector**: orders checks verification/repro/seed/cost/regression/OOD before superiority (fail-fast, cost-aware allocation).
- **M3 UncertaintyAwareDecision**: flags underpowered/borderline evidence for deferral (no auto-promotion).

No safety deltas loosened. No evaluator authority granted to candidate.

## 3. Tests
- `tests/test_gate_improver_v2.py` → **15/15 PASS**.

## 4. Improver-vs-improver dev harness (NOT confirmatory)
`experiments/improver_v1_vs_v2_harness.py` compares v1 vs v2 on the 4 real pgate1 pilot rejection decisions (same inputs, matched decision set).
Results (`experiments/v1_vs_v2_dev_results.json`):
- v2 fail-fast cost equal-or-better in all cases: **true**
- v2 memory blocks known-bad candidate (budget=2, 4 candidates): **true** (wasted_on_known_bad 0 vs 1 for v1 order)
- v2 flags underpowered evidence: **true**
- Verdict: DEV_IMPROVEMENT_OBSERVED_ON_KNOWN_FAILURES
- Caveat: not confirmatory RSI; not unseen-target improver competition; small fixed decision set.

## 5. What this does NOT establish
- No improver-vs-improver win on equivalent unseen target systems under matched compute.
- No G0->G1->G2 recursive improvement.
- No transfer to unseen task families.
- No independent replication.
- No confirmatory prereg frozen/executed.

## 6. Exact next experiment needed (blocked by compute/prereg, not by code)
**IMPROVER-CMP-1 (dev, then confirmatory):**
- Targets: pgate1/lib1-style candidate generation runs (bounded macro scheduling candidate + cost-aware gate variants) on held-out dev seeds.
- Compare: improver v1 (no memory, original order) vs v2 (memory+transfer-first+uncertainty) with identical candidate pool, identical compute budget (max N world-runs), identical evaluator (`promotion_gate_v2.py`).
- Primary: accepted valid improvements per budget; cost per accepted improvement; regressions.
- Secondary: unseen transfer, negative-transfer detections avoided.
- Must freeze prereg before confirmatory run. Must not use confirmatory seeds for tuning.

## 7. Blocked / unauthorized
- GitHub push/publish: blocked (no rotated least-privilege credential outside chat).
- LSD access/implementation: blocked (protected IP, not local).
- Confirmatory run: not started (requires frozen prereg + seed derivation + compute budget).

## Reproduction
```sh
cd /root/la-rsix-2026-12-18/30_new_evidence/rsix_evolution_2026-12-20_phase2
python3 -I -B tests/test_gate_improver_v2.py
python3 -I -B experiments/improver_v1_vs_v2_harness.py
python3 -I -B ../rsix_evolution_2026-12-20/code/verify_evidence.py manifests/manifest.json
```
