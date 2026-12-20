#!/usr/bin/env python3
"""Gate improver: improves the promotion gate policy based on observed failures.

This is a small, deterministic "improver-improves-the-improver" mechanism.
It does NOT claim autonomous scientific discovery. It does:
  - diagnose why a candidate was rejected (which criteria / lint errors)
  - propose a next-generation policy that closes observed evaluation gaps
  - tighten resource/regression limits when evidence shows slack
  - record an immutable generation-to-generation diff

The point is measurable: generation N+1 policy rejects a class of bad candidates
that generation N accepted or failed to evaluate. We test that property.
"""
from __future__ import annotations
import copy, json, hashlib, datetime

def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',',':')).encode()).hexdigest()

def diagnose(decision: dict) -> dict:
    failed = decision.get('failed', [])
    crits = {c['id']: c for c in decision.get('criteria', []) if 'id' in c}
    reasons = []
    actions = []
    for f in failed:
        c = crits.get(f)
        if c is None:
            reasons.append({'id': f, 'kind': 'lint', 'reason': f})
            if 'OOD/unseen/transfer' in f:
                actions.append({'action':'add_criterion','criterion':{'id':'unseen_transfer_noninferior','kind':'noninferiority','contrast':'<FILL_OOD_CONTRAST>','delta':0.05,'tag':'unseen'}})
            if 'memorization' in f.lower():
                actions.append({'action':'add_criterion','criterion':{'id':'memorization_guard','kind':'superiority','contrast':'<FILL_CACHE_CONTRAST>','delta':0.05}})
            if 'cost/resource' in f.lower():
                actions.append({'action':'add_criterion','criterion':{'id':'cost_ratio','kind':'cost_ratio','compute_key':'compute','candidate':'<CANDIDATE>','reference':'<MATCHED_CONTROL>','max_ratio':1.10}})
            if 'reproducibility' in f.lower():
                actions.append({'action':'add_criterion','criterion':{'id':'seed_coverage','kind':'seed_coverage','min_seeds':8}})
            continue
        reasons.append({'id': f, 'kind': c.get('kind'), 'reason': c.get('reason')})
        k = c.get('kind')
        if k == 'superiority':
            actions.append({'action':'require_stronger_evidence','id':f,'note':'candidate failed matched-compute or novelty superiority; do not relax delta; improve candidate or reject'})
        elif k == 'noninferiority':
            actions.append({'action':'block_promotion','id':f,'note':'negative transfer/regression risk observed; candidate must be redesigned'})
        elif k in ('cost_ratio','resource_budget'):
            actions.append({'action':'tighten_or_redesign','id':f,'note':'cost/resource budget exceeded; optimize candidate or keep stricter budget'})
        elif k in ('verification','reproducibility','seed_coverage'):
            actions.append({'action':'collect_evidence','id':f,'note':'evidence incomplete; cannot promote without verification/reproducibility'})
        elif k == 'regression_max':
            actions.append({'action':'block_promotion','id':f,'note':'regression exceeds bound'})
        elif k == 'novelty':
            actions.append({'action':'block_promotion','id':f,'note':'novelty/memorization guard failed'})
    return {'failed_count': len(failed), 'reasons': reasons, 'actions': actions}

def improve_policy(policy: dict, decision: dict, observed_resources: dict | None = None) -> dict:
    """Produce next-generation policy. Never loosens safety-critical constraints automatically."""
    observed_resources = observed_resources or {}
    nextp = copy.deepcopy(policy)
    nextp['parent_policy_hash'] = _sha(policy)
    nextp['generation'] = int(policy.get('generation', 0)) + 1
    diag = diagnose(decision)
    # add missing criteria suggested by lint (only if placeholders can be filled from policy context)
    existing_ids = {c.get('id') for c in nextp.get('criteria',[])}
    for act in diag['actions']:
        if act['action'] == 'add_criterion':
            crit = act['criterion']
            if crit['id'] in existing_ids: continue
            # fill obvious placeholders
            if crit.get('candidate') == '<CANDIDATE>':
                crit['candidate'] = policy.get('candidate')
            if crit.get('reference') == '<MATCHED_CONTROL>':
                crit['reference'] = policy.get('matched_control', crit['reference'])
            # only add if no unresolved placeholders remain
            if not any(isinstance(v,str) and v.startswith('<FILL_') for v in crit.values()):
                nextp.setdefault('criteria',[]).append(crit)
                existing_ids.add(crit['id'])
    # tighten resource budgets if observed resources are comfortably below limits (improves efficiency pressure)
    for c in nextp.get('criteria',[]):
        if c.get('kind') == 'resource_budget':
            for field in ('latency_ms','memory_mb','tokens'):
                lim = c.get(field); obs = observed_resources.get(field)
                if isinstance(lim,(int,float)) and isinstance(obs,(int,float)) and obs >= 0:
                    # tighten to max(observed*1.25, observed+small) but never above current limit
                    tighter = min(lim, max(obs * 1.25, obs + 1))
                    # only tighten if it meaningfully reduces slack (>10%)
                    if tighter < lim * 0.9:
                        c[field] = round(tighter, 3)
    # tighten regression bound if observed regressions are present and much lower
    regs = (decision.get('analysis_regressions') or {})
    for c in nextp.get('criteria',[]):
        if c.get('kind') == 'regression_max':
            obs = regs.get(c.get('contrast'),{}).get('max_regression')
            lim = c.get('max_regression')
            if isinstance(obs,(int,float)) and isinstance(lim,(int,float)) and obs >= 0 and obs < lim * 0.5:
                c['max_regression'] = round(max(obs * 2, 0.0), 4)  # keep 2x observed headroom, but tighter
    nextp['improver_diagnosis'] = diag
    nextp['policy_hash'] = _sha({k:v for k,v in nextp.items() if k != 'policy_hash'})
    return nextp

def generation_record(gen: int, policy: dict, decision: dict, observed_resources: dict | None = None) -> dict:
    return {
        'generation': gen,
        'timestamp_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'policy_hash': _sha(policy),
        'candidate': policy.get('candidate'),
        'decision': decision.get('decision'),
        'failed': decision.get('failed', []),
        'n_criteria': len(decision.get('criteria',[])),
        'n_passed': sum(1 for c in decision.get('criteria',[]) if c.get('passed')),
        'resources': observed_resources or {},
    }

if __name__ == '__main__':
    import sys
    pol = json.load(open(sys.argv[1]))
    dec = json.load(open(sys.argv[2]))
    res = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
    out = improve_policy(pol, dec, res)
    print(json.dumps(out, indent=2))
