# Reproducibility (Stage 20.35)

Status: DRAFT RESEARCH ARTIFACT (read-only reanalysis of existing evidence; no new campaigns run)
Date: 2026-12-25
Scope commit (evidence source): db1ed59be0bcd354fc8a334caa2c382a80d37433 (research/b731b1)

## Scope
Read-only reanalysis of existing frozen artifacts. No new campaigns run. No frozen artifacts modified.

## Reproduce the power audit
From repo root (`/root/la-rsix-2026-12-18/10_working/cain-42-rsi-x`, commit `db1ed59...`):

    python3 - <<'PY'
    import json, math, statistics, random
    c2 = json.load(open('experiments/campaign2/second_order_campaign2.json'))
    g0=c2['g0_yields']; g7=c2['selected_yields']
    diffs=[a-b for a,b in zip(g7,g0)]
    n=len(diffs); mean_d=sum(diffs)/n; sd_d=statistics.stdev(diffs); se=sd_d/math.sqrt(n)
    print('n=',n,'mean=',mean_d,'sd=',sd_d,'se=',se)
    print('MDE80_one_sided=',(1.645+0.8416)*sd_d/math.sqrt(n))
    print('n_for_observed_80=',math.ceil(((1.645+0.8416)*sd_d/abs(mean_d))**2))
    rng=random.Random(20261218); B=20000
    boots=[]
    for _ in range(B):
        s=[diffs[rng.randrange(n)] for _ in range(n)]
        boots.append(sum(s)/n)
    boots.sort()
    print('CI95_bootstrap=',boots[int(0.025*B)], boots[int(0.975*B)])
    PY

Expected: n=30, mean=0.005246764093840739, sd=0.074029561555097, MDE80~=0.0336086, n_for_observed_80=1231, CI95~=(-0.02040, 0.03101).

## Inputs (frozen, read-only)
- experiments/campaign2/second_order_campaign2.json
- experiments/campaign2/preregistration_campaign2.json
- experiments/campaign2/compounding_g0_g10.json
- experiments/second_order/g0_vs_g5_policy_yield.json
- research/b731b1/so2/PREREGISTRATION.md
- improver/evaluation_engine/evaluator.py

## Outputs (new, this folder only)
power_audit.json, RSIX_SECOND_ORDER_POWER_AUDIT.md, RSIX_COMPOUNDING_BOTTLENECK_ANALYSIS.md, RSIX_NEXT_CONFIRMATORY_PREREGISTRATION.md, RSIX_CAMPAIGN_AUTHORIZATION_DESIGN.md, RSIX_STAGE_20_35_42_ROADMAP.md, REPRODUCIBILITY.md, MANIFEST.sha256

## Notes
- Bootstrap uses deterministic seed 20261218 (original seed not recorded).
- No missing episode data manufactured; raw data is 30 paired yields in campaign2 JSON.
- No campaigns run, no code modified.
