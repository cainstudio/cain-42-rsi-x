# Campaign 4C Audit (local)

## Scope
Audited local `/root/RSI-X` artifacts and read-only remote `cainstudio/cain-42-rsi-x` (`f988c64` main; evidence branch `campaign4b-dev-evidence-2026-12-20` at `9ae1ccd`).

## Verified
- v2 bundle: offline verifier 65/65 PASS; tamper PASS (`experiments/v2_evidence_driven_selfmod/`).
- C3 verifier: PASS (local artifacts). Key finding confirmed: selected G9 within random-policy range (INCONCLUSIVE).
- C4 dev pilot: REDESIGN (delta +0.00278 CI [-0.01256,+0.02299], win 0.4).
- C4B instrumented dev pilot: REDESIGN primary (delta +0.00679 CI [-0.01374,+0.03150], p=0.259, win 0.4); shrinkage diagnostic PDE 0.0283 vs RPS 0.0735.

## Discrepancies / limits
- Remote main lacked campaign3 artifacts at audit time.
- Local C3 has provenance-label inconsistency (experiments/campaign3 vs reports/CAMPAIGN3_REPORT.md).
- Claimed 4B frozen-dev artifacts exist locally (prereg hash 339304da… matches stated hash) but chat-claimed summary numbers were not endorsed without full raw reconciliation in this session.
- No confirmatory runs executed/published.

## Claim-to-artifact rule
No claim without: source/config/raw result/analysis/verifier/hash. Dev results are dev-only.
