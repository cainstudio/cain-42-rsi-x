# 4F.11 Baseline Reconciliation

## Verified commits
- 4F.9: `e8215428f2a72369a036baf9e353dd0f1cd1ed36` (campaign4f9-operation-level-authorization-2026-12-20) — operation-level guards on 8 runners, 8/8 + 4/4 tests.
- 4F.10 ledger: `9565c2394af3144ea4645c588bdbbf8cabc7e827` (campaign4f10-durable-auth-ledger-2026-12-20) — sqlite ledger prototype, 6/6 tests.
- 4F.10 bounded closure: `140cb8be17edaa271df325cc763024de66de3def` (campaign4f10-bounded-closure-2026-12-20) — different lineage (common ancestor 8b1a7c6), bounded closure increment. Not merged; preserved.

## Integration decision
Built 4F.11 on top of 9565 (ledger line) without rewriting 140cb8. Added protected state-mutation demo using ledger consumption.
