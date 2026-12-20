# RSI-X / HEARTFORGE / CRYPTON Evolution Report (Local, 2026-12-20)

**Status:** Local engineering + evidence package only. **No GitHub push performed. No credentials used or requested.**  
**AGI/RSI claim:** NOT ESTABLISHED. This is a bounded engineering increment with local verification.

## 1. Phase 0 — Recovered baseline (actual state)

| Component | Local path | Git remote / branch | HEAD | Notes |
|---|---|---|---|---|
| LIB-1 experiment (completed) | `/root/la-rsix-2026-12-18/20_experiments/lib1` | local repo | `d5005f4` (master) | Completed confirmatory study. Verifier PASS, 6/6 tamper detected (`confirm/VERIFY_OUTPUT.txt`). |
| LIB-1 review mirror | `/root/la-rsix-2026-12-18/10_working/lib1-review` | origin has `la-lib1-90ab58` | `47bf21c` (la-lib1-90ab58) | Contains independent forensic review commit. |
| pgate1 working repo | `/root/la-rsix-2026-12-18/10_working/pgate1` | origin `/root/.../lib1-review` | `d5005f4` (branch `la-pgate1-90ab58`) | Has untracked `pgate1/` implementation (promotion_gate + pgate1 cost-aware gate + pilot). Preserved untouched. |
| RSI-X research repo | `/root/la-rsix-2026-12-18/10_working/cain-42-rsi-x` | `https://github.com/cainstudio/cain-42-rsi-x.git` | `ba2188b` (`research/b731b1`) | Research updates; G0-G5 re-execution failure noted in commit message; no local modifications. |
| rsix-hq | `/root/la-rsix-2026-12-18/10_working/rsix-hq` | `https://github.com/cainstudio/cain43-rsi-improver-001.git` | `8371bd7` | Evidence HQ/docs; includes adaptive selection roadmap. |
| HEARTFORGE/CRYPTON clone | `/tmp/cain42-pr4` | `https://github.com/cainstudio/cain-42-heartforge.git` | `3160491` (`research/rsi-policy-selection-v2`) | Clean checkout; no local modifications. |
| ARX experiment | `/root/la-rsix-2026-12-18/20_experiments/arx/repo` | local evidence dir | n/a (LIB-1-derived structure) | Contains confirm artifacts; REPORT/ANALYSIS match LIB-1 verdict (INHERITANCE_SPECIFIC_BUT_COMPUTE_EXPLAINED) — treated as baseline evidence copy, not a new ARX success claim. |

### LIB-1 recovered findings (from `REPORT.md`, commit `d5005f4`)
- Verdict (preregistered): **INHERITANCE_SPECIFIC_BUT_COMPUTE_EXPLAINED**. Not evidence of RSI.
- H1 (inherit vs matched compute): **not supported** (mean -0.0203, 95% CI [-0.0906, +0.0563], wins 15/32).
- H2 (vs random lib): supported (+0.233). H4 (vs fresh lineage): supported (+0.172).
- H3 (vs fragment cache): not supported (-0.0266) — no abstraction-over-memorization evidence.
- H5 compounding: **negative** (gap shrinks G1->G3).
- H6 unseen-motif transfer: **negative transfer** (-0.200). H7 structural non-inferiority: **failed**.
- Proposed next step (from LIB-1): cost-aware promotion gate + bounded macro scheduling.

### RSIX-ADAPTIVE-IMPROVER-002
- No artifact named exactly `RSIX-ADAPTIVE-IMPROVER-002` was found in `/root/la-rsix-2026-12-18` or `/tmp` by filename/content search.
- Closest related implemented artifacts: `improver3` in `cain-42-rsi-x`/la-dev PS1/PS2 line (hypothesis-driven meta-improver; PS2 dev pilot inconclusive) and `RSIX_ADAPTIVE_SELECTION_ROADMAP.md` in rsix-hq. Status: **not located as a completed named implementation**; treated as unresolved/missing identifier.

### LSD (Phase 9 target)
- `cainstudio/cain42-lsd-large-scale-discovery` is **not present locally**. No clone found.
- Mission constraint: repository previously identified as protected/no-LICENSE IP; no public visibility/distribution assumption; no publication without explicit authorization and legal/access review. **No LSD code was copied, modified, or published.**

## 2. Phase 1 — Cost-aware promotion gate (implemented locally)

### Existing preserved work (untouched)
- `/root/la-rsix-2026-12-18/10_working/pgate1/pgate1/code/promotion_gate.py` — outer fail-closed gate (superiority, noninferiority, cost_ratio, verification, reproducibility). Tests: **10/10 PASS**.
- `/root/la-rsix-2026-12-18/10_working/pgate1/pgate1/code/pgate1.py` — cost-aware library promotion experiment (COSTGATE, probe split, pruning, matched-cost control).

### New evolution (this package)
Implemented `code/promotion_gate_v2.py` (fail-closed) extending PGATE-1 with Phase-1 required checks:

- **Positive transfer / matched-compute superiority:** superiority criterion with Holm-adjusted one-sided bootstrap p + effect delta; policy lint requires at least one superiority criterion.
- **Negative transfer / regression risk:** noninferiority criteria (OOD/unseen/structural tags) + `regression_max` criterion (max per-world regression bound). Policy lint requires OOD/unseen non-inferiority.
- **Computational cost/latency/memory/token consumption:** `cost_ratio` (compute incl. invention) + `resource_budget` (latency_ms, memory_mb, tokens).
- **Generalization outside training/dev distribution:** policy lint rejects policies lacking OOD/unseen/transfer non-inferiority.
- **Reproducibility across independent seeds:** `seed_coverage` + `reproducibility` (byte-identical reruns, 0 different).
- **Confidence intervals/statistical significance:** CI carried through decision records; significance via Holm+bootstrap p; fail-closed on missing/NaN.
- **Memorization vs new capability:** policy lint requires cache/fragment/random superiority or explicit `novelty` ratio criterion.
- **Automatic rejection:** any missing field/contrast/evidence/NaN/unknown kind/lint error => REJECT.

Tests: `code/test_promotion_gate_v2.py` — **19/19 PASS**.

### Real-evidence decision (LIB-1 retroactive)
Command:
```sh
python3 -I -B code/promotion_gate_v2.py policies/lib1_retro_policy_v2.json \
  /root/la-rsix-2026-12-18/20_experiments/lib1/confirm/ANALYSIS.json \
  /root/la-rsix-2026-12-18/20_experiments/lib1/confirm/VERIFY_OUTPUT.txt
```
Result: **REJECT** (expected, matches LIB-1). Failed: `beats_matched_compute`, `beats_memorisation_cache`, `unseen_transfer_noninferior`, `structural_noninferior`. Passed: cost ratio (0.557), seed coverage (32), verification PASS, 4/4 byte-identical reruns. Decision artifact: `evidence/decisions/lib1_retro_decision.json`.

## 3. Phase 2 — Improver-improves-the-improver (bounded, measurable)

Implemented `code/gate_improver.py`: deterministic diagnosis + next-generation policy synthesis.
- Diagnoses failed criteria/lint errors.
- Produces generation N+1 policy with parent hash, diagnosis, and explicit actions.
- Never loosens safety-critical deltas automatically.
- Tightens resource budgets only when observed evidence shows large slack (efficiency pressure).
- Records generation metadata.

Tests: `code/test_gate_improver.py` — **10/10 PASS**.

Observed run (real LIB-1 failure): generation 0 -> 1, `parent_policy_hash` recorded, actions = require stronger matched-compute evidence; block promotion on negative transfer / structural regression. Artifact: `evidence/decisions/lib1_policy_gen1.json`.

**What this demonstrates (narrow):** the gate-improvement mechanism can convert observed evaluation failures into a stricter next-generation policy and an auditable generation record.  
**What this does NOT demonstrate:** autonomous RSI, general invention, or improved unseen-task problem-solving. A candidate improver has not yet passed the full preregistered promotion gate on unseen tasks.

## 4. Phase 3/4/5 (CRYPTON/HEARTFORGE/RSI-X integration) — local integrity increment only

Implemented `code/verify_evidence.py` (SHA-256 manifest build/verify) and `evidence/manifests/manifest.json`.
- Manifest verification: **OK (8 artifacts)**.
- Provides tamper-detectable local provenance for this package. Not a cryptographic chain, not a signature system, not scientific validation.

Not implemented (blocked/missing): LSD integration, cross-system HEARTFORGE<->LSD<->CRYPTON runtime, signed provenance, remote publication, multi-generation unseen-task promotion experiment showing net improvement.

## 5. Phase 9 (LSD) — blocked by access/IP constraints

- LSD repo not present locally; cannot inspect B5/B6/B7/B7C code here.
- Protected IP / no-license / no-publication-without-authorization constraints apply.
- No token use, no cloning/push with compromised credential, no redistribution. 

## 6. Security & publication compliance

- Did **not** use, print, retrieve, or push with the compromised/provided token.
- Did **not** request credentials in conversation.
- Did **not** publish any remote changes. No commit/push/PR/release claimed.
- Existing local work preserved; no destructive overwrites.

## 7. Reproduction (local)

```sh
cd /root/la-rsix-2026-12-18/30_new_evidence/rsix_evolution_2026-12-20
python3 -I -B code/test_promotion_gate_v2.py
python3 -I -B code/test_gate_improver.py
python3 -I -B code/verify_evidence.py evidence/manifests/manifest.json
python3 -I -B code/promotion_gate_v2.py policies/lib1_retro_policy_v2.json \
  /root/la-rsix-2026-12-18/20_experiments/lib1/confirm/ANALYSIS.json \
  /root/la-rsix-2026-12-18/20_experiments/lib1/confirm/VERIFY_OUTPUT.txt
python3 -I -B code/gate_improver.py policies/lib1_retro_policy_v2.json evidence/decisions/lib1_retro_decision.json
```

## 8. Remaining limitations / next experimentally justified target

1. **Run PGATE-1/ARX cost-aware gate experiment to completion under a frozen prereg** (the existing pgate1 pilot/ARX state is present but not promoted here). Evaluate `LIB_COSTGATE` vs `MATCHED_COST` on unseen+structural with this v2 gate.
2. **Bounded macro scheduling** (LIB-1 proposal) as a candidate improver; test against matched compute and OOD transfer.
3. **Locate/confirm RSIX-ADAPTIVE-IMPROVER-002** (missing identifier) or record as absent.
4. **LSD**: only after authorized access/legal review; start with forensic inventory of B5/B6/B7/B7C in a controlled private environment.
5. **Publish** only with newly rotated least-privilege credential via approved secure mechanism outside chat; verify remote state after push.
