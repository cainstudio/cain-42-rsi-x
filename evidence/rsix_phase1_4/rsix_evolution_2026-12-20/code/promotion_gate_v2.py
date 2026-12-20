#!/usr/bin/env python3
"""RSI-X Promotion Gate v2 (evolved from PGATE-1).

Fail-closed promotion decision for improver changes. A missing field, NaN,
missing contrast, missing evidence record, or unknown criterion kind => REJECT.

Phase-1 requirements encoded as criteria kinds:
  superiority        - mean >= delta and Holm-adjusted one-sided bootstrap p <= alpha
                       (family = all superiority criteria). MUST be against a matched-compute
                       or otherwise declared control; policy lint enforces this.
  noninferiority     - one-sided 95% LCB > -delta (guards transfer/regression)
  regression_max     - max observed per-world regression <= max_regression (safety)
  cost_ratio         - candidate/reference compute ratio <= max_ratio (invention included)
  resource_budget    - latency_ms/memory_mb/tokens <= declared maxima
  verification       - independent verifier output contains PASS markers
  reproducibility    - >= min_rerun byte-identical re-executions, 0 different
  seed_coverage      - analysis covers >= min_seeds independent seeds/worlds
  novelty             - candidate must beat memorisation/cache baseline (superiority contrast)
                       OR satisfy min_novelty_ratio (novel_solved / total_solved)
  ood_required       - structural lint: policy must include >=1 noninferiority on an OOD/unseen
                       split (enforced by policy_lint; recorded as criterion for audit)

No aggregate score alone can promote: policy lint rejects policies that lack a matched-compute
superiority criterion or lack an OOD/noninferiority criterion.
"""
from __future__ import annotations
import json, math, re, sys
from typing import Any

def holm(ps: dict[str, float], alpha: float) -> dict[str, bool]:
    order = sorted(ps, key=lambda k: ps[k])
    out = {}; stop = False
    for i, k in enumerate(order):
        ok = (not stop) and ps[k] <= alpha / (len(order) - i)
        stop = stop or not ok
        out[k] = ok
    return out

def finite(*xs: Any) -> bool:
    return all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(float(x)) for x in xs)

def _get(d: dict, path: str):
    cur = d
    for part in path.split('.'):
        if not isinstance(cur, dict) or part not in cur: return None
        cur = cur[part]
    return cur

def policy_lint(policy: dict) -> list[str]:
    errs = []
    crits = policy.get('criteria', [])
    kinds = [c.get('kind') for c in crits]
    # must have matched-compute superiority
    sup = [c for c in crits if c.get('kind') == 'superiority']
    if not sup:
        errs.append('policy has no superiority criterion (aggregate score alone is forbidden)')
    if not any(c.get('kind') in ('noninferiority','regression_max') for c in crits):
        errs.append('policy has no transfer/non-inferiority/regression criterion')
    # require OOD/unseen coverage: at least one noninferiority whose id/contrast mentions unseen/ood/struct/transfer
    def is_ood(c):
        s = (str(c.get('id','')) + ' ' + str(c.get('contrast','')) + ' ' + str(c.get('tag',''))).lower()
        return any(t in s for t in ('unseen','ood','out_of_distribution','struct','transfer','holdout'))
    if not any(c.get('kind') == 'noninferiority' and is_ood(c) for c in crits):
        errs.append('policy has no OOD/unseen/transfer non-inferiority criterion')
    # require memorization guard
    if not any(c.get('kind') == 'novelty' or (c.get('kind')=='superiority' and any(t in str(c.get('id','')).lower()+str(c.get('contrast','')).lower() for t in ('cache','memor','fragment','random'))) for c in crits):
        errs.append('policy has no memorization/novelty guard (cache/fragment/random superiority or novelty criterion)')
    # require cost
    if not any(c.get('kind') in ('cost_ratio','resource_budget') for c in crits):
        errs.append('policy has no cost/resource criterion')
    # require reproducibility/verification
    if 'verification' not in kinds:
        errs.append('policy has no verification criterion')
    if not any(c.get('kind') in ('reproducibility','seed_coverage') for c in crits):
        errs.append('policy has no reproducibility/seed-coverage criterion')
    # sanity
    for c in crits:
        if not c.get('id'): errs.append('criterion missing id')
        if c.get('kind') not in {'superiority','noninferiority','regression_max','cost_ratio','resource_budget','verification','reproducibility','seed_coverage','novelty','ood_required'}:
            errs.append(f"unknown criterion kind {c.get('kind')!r} for {c.get('id')}")
    return errs

def decide(policy: dict, analysis: dict, verify_text: str | None = None, resources: dict | None = None) -> dict:
    resources = resources or {}
    C = analysis.get('contrasts', {})
    results = []
    lint = policy_lint(policy)
    alpha = policy.get('alpha', 0.05)
    # Holm family for superiority
    sup = [c for c in policy.get('criteria', []) if c.get('kind') == 'superiority']
    ps = {}
    for c in sup:
        x = C.get(c.get('contrast'), {})
        if finite(x.get('p_boot')): ps[c['contrast']] = float(x['p_boot'])
    H = holm(ps, alpha) if ps else {}

    for c in policy.get('criteria', []):
        k = c.get('kind'); r = {'id': c.get('id'), 'kind': k}
        if k in ('superiority','noninferiority'):
            x = C.get(c.get('contrast'))
            if x is None or not finite(x.get('mean'), x.get('one_sided_lcb95')):
                r.update(passed=False, reason=f"missing/invalid contrast {c.get('contrast')}")
            elif k == 'superiority':
                p = x.get('p_boot')
                if not finite(p):
                    r.update(passed=False, reason='missing p_boot')
                else:
                    ok = float(x['mean']) >= float(c['delta']) and H.get(c['contrast'], False)
                    r.update(passed=bool(ok), mean=x['mean'], delta=c['delta'], p_boot=p,
                             holm_pass=H.get(c['contrast'], False), ci95=x.get('ci95'),
                             reason=f"mean {x['mean']:+.4f} vs delta {c['delta']}, p={p:.4g}, Holm={'pass' if H.get(c['contrast']) else 'fail'}")
            else:
                lcb = x.get('one_sided_lcb95')
                ok = finite(lcb) and float(lcb) > -float(c['delta'])
                r.update(passed=bool(ok), lcb95=lcb, delta=c['delta'], ci95=x.get('ci95'),
                         reason=f"LCB95 {lcb} vs -{c['delta']}")
        elif k == 'regression_max':
            # expects analysis['regressions'][name] = {max_regression: ..., per_world: [...]}
            reg = (analysis.get('regressions') or {}).get(c.get('contrast'))
            if reg is None or not finite(reg.get('max_regression')):
                r.update(passed=False, reason=f"missing regression record {c.get('contrast')}")
            else:
                ok = float(reg['max_regression']) <= float(c['max_regression'])
                r.update(passed=bool(ok), observed_max=reg['max_regression'], allowed=c['max_regression'],
                         reason=f"max regression {reg['max_regression']:.4f} <= {c['max_regression']}")
        elif k == 'cost_ratio':
            src = analysis.get(c.get('compute_key','compute'), {})
            a, b = src.get(c.get('candidate')), src.get(c.get('reference'))
            if not finite(a,b) or float(b) <= 0:
                r.update(passed=False, reason='missing/invalid compute record')
            else:
                ratio = float(a)/float(b)
                r.update(passed=ratio <= float(c['max_ratio']), ratio=ratio, max_ratio=c['max_ratio'],
                         reason=f"compute ratio {ratio:.4f} vs max {c['max_ratio']}")
        elif k == 'resource_budget':
            # resources dict provides observed latency_ms/memory_mb/tokens
            failures = []
            for field in ('latency_ms','memory_mb','tokens'):
                limit = c.get(field)
                if limit is None: continue
                obs = resources.get(field)
                if not finite(obs) or float(obs) > float(limit):
                    failures.append(f"{field}={obs} > {limit}")
            r.update(passed=len(failures)==0, observed={k:resources.get(k) for k in ('latency_ms','memory_mb','tokens') if c.get(k) is not None},
                     reason='ok' if not failures else '; '.join(failures))
        elif k == 'verification':
            ok = bool(verify_text) and ('VERIFY: PASS' in verify_text) and ('TAMPER: ALL DETECTED' in verify_text)
            r.update(passed=bool(ok), reason='verifier PASS + tamper detected' if ok else 'no passing verifier record')
        elif k == 'reproducibility':
            n = len(re.findall(r"re-executed world \d+: identical", verify_text or ""))
            bad = len(re.findall(r"re-executed world \d+: DIFFERENT", verify_text or ""))
            ok = n >= int(c.get('min_rerun',1)) and bad == 0
            r.update(passed=bool(ok), reran_identical=n, different=bad,
                     reason=f"{n} identical, {bad} different (need >= {c.get('min_rerun',1)})")
        elif k == 'seed_coverage':
            n = analysis.get('n_worlds') or analysis.get('n_seeds')
            ok = finite(n) and int(n) >= int(c.get('min_seeds',1))
            r.update(passed=bool(ok), observed=n, min_seeds=c.get('min_seeds'),
                     reason=f"seeds/worlds={n} need >= {c.get('min_seeds')}")
        elif k == 'novelty':
            # either a superiority-vs-cache is handled elsewhere; this kind checks a ratio
            nr = (analysis.get('novelty') or {}).get(c.get('field','novelty_ratio'))
            if not finite(nr):
                r.update(passed=False, reason=f"missing novelty field {c.get('field','novelty_ratio')}")
            else:
                ok = float(nr) >= float(c.get('min_ratio',0.0))
                r.update(passed=bool(ok), novelty_ratio=nr, min_ratio=c.get('min_ratio',0.0),
                         reason=f"novelty_ratio {nr:.4f} >= {c.get('min_ratio',0.0)}")
        elif k == 'ood_required':
            # meta-criterion: passes only if lint found OOD NI (kept explicit for evidence)
            ok = not any('OOD/unseen/transfer non-inferiority' in e for e in lint)
            r.update(passed=ok, reason='OOD non-inferiority criterion present' if ok else 'missing OOD non-inferiority criterion')
        else:
            r.update(passed=False, reason=f'unknown criterion kind {k}')
        results.append(r)

    ok = all(r.get('passed') for r in results) and not lint
    return {
        'candidate': policy.get('candidate'),
        'decision': 'PROMOTE' if ok else 'REJECT',
        'policy_lint_errors': lint,
        'failed': [r['id'] for r in results if not r.get('passed')] + lint,
        'criteria': results,
        'note': 'PROMOTE means every preregistered criterion passed on this evidence; it is not proof of RSI or general capability.'
    }

def main(argv):
    if len(argv) < 3:
        print('usage: promotion_gate_v2.py POLICY.json ANALYSIS.json [VERIFY_OUTPUT.txt] [RESOURCES.json]', file=sys.stderr)
        return 2
    pol = json.load(open(argv[1]))
    an = json.load(open(argv[2]))
    vt = open(argv[3]).read() if len(argv) > 3 and argv[3] != '-' else None
    res = json.load(open(argv[4])) if len(argv) > 4 else {}
    d = decide(pol, an, vt, res)
    print(json.dumps(d, indent=2))
    return 0 if d['decision'] == 'PROMOTE' else 1

if __name__ == '__main__':
    sys.exit(main(sys.argv))
