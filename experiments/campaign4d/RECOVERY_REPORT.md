# Campaign 4D Recovery Report (2026-12-20)

## Public baseline (verified)
- Repo: https://github.com/cainstudio/cain-42-rsi-x
- Branch: `campaign4b-dev-evidence-2026-12-20`
- Commit: `9ae1ccd0048c58e809d1d6edb5be5c08b837cb8d` (parent `ff76188`)
- Contains: v2 evidence-driven self-mod bundle, campaign4/4b dev pilots, evidence index, FIRME AI success report.

## Local recovered work (not published)
### Verified (reproduced/executed this session)
- C3 audit: `scripts/verify_campaign3.py` PASS; random-null within range (INCONCLUSIVE).
- C4 procedural discovery: `improver/policy_discovery/discover.py` (guided/random/reliability_first), prereg draft, 6-trial dev pilot (`reports/campaign4_dev/`) — guided>random but both<baseline.
- C4B frozen dev: prereg frozen (SHA256 `339304da58ed364d444d1adf6db1cd925fb5bc6762e06bea7614b89032bad095`), 20 paired trials budget-matched (`experiments/campaign4b/dev_trials.json`, `dev_summary.json`) — NO PROMOTION (rel-base +0.01527 CI crosses 0; rel-random +0.02604 CI crosses 0 p=0.0515).
- Gate validation probe (operational, N=12 proxy): FP 28.6%, FN 60% — NOT validated.
- Power: ~77–84 paired trials for MDE 0.02 @80% (observed SD).

### Unverified / incomplete
- Local G11-G15 run (`run_campaign3.py`) — separate from published package; showed regression/instability on original sealed suite; not promoted.
- Campaign 4C full package — NOT BUILT (only requirements discussed).
- GitHub publication of local work — BLOCKED (no authorized credentials/remote).

## Safety
- No historical evidence overwritten.
- No confirmatory runs executed.
- No claims promoted.
