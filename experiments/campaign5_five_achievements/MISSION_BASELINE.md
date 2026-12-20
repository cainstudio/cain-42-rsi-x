# Mission Baseline (Phase 0)

## Repository / commit
- Repository: cainstudio/cain-42-rsi-x (local checkout /tmp/opencode/cain-42-rsi-x)
- Branch: campaign4f7c-operation-level-authorization-2026-12-20
- Commit: 3b1aea87b651b0e075325f480bac90861b75ed0d
- Working tree: dirty (untracked campaign4 draft files present; not modified by this mission)

## Reconciled evidence (known, verified in this session where noted)
- Campaign 3: reproduced (same-operator) — verifier PASS; full rerun matched saved results. Result: G9 vs G0 +0.021264, CI [-0.009066,+0.050186], p=0.08525, INCONCLUSIVE/NOT SUPPORTED; selected within random-policy range.
- Campaign 4 (local dev): guided worse than random holdout delta -0.01406 (CI [-0.04360,0.01181], N=10) — NO_CREDIBLE_ADVANTAGE/REDESIGN.
- Campaign 4B frozen dev (N=20): prereg hash 339304da58ed364d444d1adf6db1cd925fb5bc6762e06bea7614b89032bad095 verified. rel-base +0.01527 CI [-0.01501,+0.04770]; rel-random +0.02604 CI [-0.00497,+0.05423]; 10 promoted/10 rejected. DEV_NOT_CONFIRMED_NO_PROMOTION.
- Campaign 4C dev (N=5): failure-conditioned did not beat random on holdout. INSUFFICIENT_EVIDENCE/REDESIGN.
- RSI-X v2 (published branch evidence): G0→G5 +0.106428 CI [+0.029574,+0.183282] (synthetic scope, supported). Second-order +0.035042 CI [-0.003952,+0.073828] INCONCLUSIVE.
- Security: 8 known runners fail-closed on direct invocation (8/8 block tests) on 4F.6 audit line; universal enforcement NOT ESTABLISHED; atomic durable consumption BLOCKED; external key custody BLOCKED.
- LSD Engine source: NOT PRESENT in workspace. HEARTFORGE/CRYPTON: separate packages, not runtime-integrated closed loop.

## Classification
- Independently replicated: NONE (0).
- Internally reproduced (same operator): Campaign 3.
- Confirmatory: NONE.
- Exploratory/dev-only: C2/C3/C4/C4B/C4C/4G dev work.
- Static inspection only: 4F.5R/4F.7B/4F.7C reconciliation/audits.
- Runtime tested (gate-level): 4F.3 boundary tests, 4F.6 runner block tests.
- Blocked/incomplete: confirmatory runs, universal enforcement, external replication, LSD integration.

## Leakage/bias/risks identified
- Selection bias / winner's curse (C4B). 
- One-sided p vs two-sided CI presentation mismatch (C4B/C3).
- Small N / underpowered dev studies.
- Transfer gate exposure risk if SCHED/ROUTE used during tuning.
- No external replication; same-operator reproductions only.

## Blockers (prioritized)
1. No independent external replication.
2. No fresh-task confirmatory superiority over matched random/baseline (CI crosses zero; MDE not met).
3. No second-order improvement demonstrated on untouched evaluation.
4. No multi-generation transfer demonstrated.
5. Security: universal enforcement/atomic consumption/external key custody not operational.
6. LSD source missing; no real four-system runtime loop.
