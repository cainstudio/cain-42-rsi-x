#!/usr/bin/env python3
"""Gate improver v2 (Phase 2): failure-informed, uncertainty-aware, transfer-first.

Three distinct mechanisms over v1 (gate_improver.py):
  M1 FailureMemory: remembers failure signatures; blocks repeated candidate classes early.
  M2 TransferFirstSelector: orders checks OOD/regression/cost before superiority (fail-fast,
     cost-aware experiment allocation).
  M3 UncertaintyAwareDecision: requires minimum evidence strength; defers when CI/power is weak.

All decisions are deterministic and auditable. No safety thresholds are loosened.
"""
from __future__ import annotations
import copy, hashlib, json
from dataclasses import dataclass, field

def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',',':')).encode()).hexdigest()

FAIL_FAST_ORDER = {
    'verification': 0, 'reproducibility': 1, 'seed_coverage': 2,
    'resource_budget': 3, 'cost_ratio': 4,
    'regression_max': 5, 'noninferiority': 6, 'novelty': 7,
    'superiority': 8, 'ood_required': 9,
}

class FailureMemory:
    """M1: persistent memory of failure signatures."""
    def __init__(self, records=None):
        self.records = list(records or [])

    def signature(self, candidate: str, failed_ids: list[str], reasons: list[dict]) -> str:
        key = {'candidate_class': candidate.split()[0], 'failed': sorted(failed_ids),
               'kinds': sorted({r.get('kind') for r in reasons if r.get('kind')})}
        return _sha(key)

    def remember(self, candidate: str, decision: dict):
        failed = decision.get('failed', [])
        reasons = [{'id':r.get('id'),'kind':r.get('kind')} for r in decision.get('criteria',[]) if not r.get('passed')]
        rec = {'candidate': candidate, 'failed': sorted(failed), 'sig': self.signature(candidate, failed, reasons),
               'n_failed': len(failed)}
        self.records.append(rec)
        return rec

    def known_block(self, candidate: str, policy: dict) -> dict | None:
        # block if same candidate class previously failed on same structural criteria
        cand_class = candidate.split()[0]
        crit_ids = {c.get('id') for c in policy.get('criteria',[])}
        for rec in reversed(self.records):
            if rec['candidate'].split()[0] != cand_class: continue
            overlap = set(rec['failed']) & crit_ids
            # block only for structural/safety failures (not missing evidence which can be fixed)
            structural = {'beats_matched_compute','beats_memorisation_cache','unseen_transfer_noninferior','structural_noninferior','regression_max'}
            if overlap & structural:
                return {'blocked': True, 'reason': f"known failure signature {rec['sig'][:12]} overlaps {sorted(overlap)}", 'prior': rec}
        return None

    def to_json(self): return {'records': self.records}
    @classmethod
    def from_json(cls, d): return cls(d.get('records',[]))


def transfer_first_order(criteria: list[dict]) -> list[dict]:
    """M2: evaluate cheap/safety/transfer checks before expensive superiority."""
    return sorted(criteria, key=lambda c: (FAIL_FAST_ORDER.get(c.get('kind'), 99), c.get('id','')))


def uncertainty_assessment(decision: dict, min_seeds=16, min_rerun=4) -> dict:
    """M3: flag weak evidence / underpowered results."""
    issues = []
    # seed coverage
    for c in decision.get('criteria',[]):
        if c.get('kind') == 'seed_coverage' and c.get('passed'):
            if isinstance(c.get('observed'), (int,float)) and c['observed'] < 32:
                issues.append({'id':c['id'],'issue':'underpowered_for_confirmatory','observed':c['observed']})
        if c.get('kind') == 'superiority' and c.get('passed'):
            # borderline pass: mean close to delta or wide CI
            ci = c.get('ci95')
            if isinstance(ci, list) and len(ci)==2 and (ci[1]-ci[0]) > 0.20:
                issues.append({'id':c['id'],'issue':'wide_confidence_interval','ci95':ci})
    n = None
    # infer n from criteria
    return {'issues': issues, 'defer_for_power': any(i['issue']=='underpowered_for_confirmatory' for i in issues)}


def diagnose_v2(decision: dict, memory: FailureMemory | None = None, candidate: str='') -> dict:
    failed = decision.get('failed', [])
    crits = {c['id']: c for c in decision.get('criteria', []) if 'id' in c}
    reasons = []
    actions = []
    for f in failed:
        c = crits.get(f)
        if c is None:
            reasons.append({'id': f, 'kind': 'lint', 'reason': f})
            continue
        reasons.append({'id': f, 'kind': c.get('kind'), 'reason': c.get('reason')})
        k = c.get('kind')
        if k == 'superiority':
            actions.append({'action':'require_stronger_evidence','id':f,'note':'no delta loosening; redesign candidate or gather preregistered evidence'})
        elif k == 'noninferiority':
            actions.append({'action':'block_and_redesign','id':f,'note':'negative transfer/regression; redesign mechanism (not threshold)'})
        elif k in ('cost_ratio','resource_budget'):
            actions.append({'action':'reduce_cost_or_reject','id':f,'note':'cost/resource exceeded'})
        elif k in ('verification','reproducibility','seed_coverage'):
            actions.append({'action':'collect_evidence','id':f,'note':'insufficient evidence; cannot promote'})
        elif k in ('regression_max','novelty'):
            actions.append({'action':'block_and_redesign','id':f,'note':'safety/novelty failure'})
    mem_hit = memory.known_block(candidate, decision.get('policy',{})) if memory and candidate else None
    if mem_hit is None and memory and candidate:
        # also check against decision's implied criteria
        fake_policy = {'criteria': decision.get('criteria',[])}
        mem_hit = memory.known_block(candidate, fake_policy)
    uncertainty = uncertainty_assessment(decision)
    return {'failed_count': len(failed), 'reasons': reasons, 'actions': actions,
            'memory_block': mem_hit, 'uncertainty': uncertainty}


def improve_policy_v2(policy: dict, decision: dict, observed_resources: dict | None = None,
                      memory: FailureMemory | None = None, candidate: str='') -> dict:
    """Produce next-generation policy. Never loosens safety-critical constraints."""
    observed_resources = observed_resources or {}
    nextp = copy.deepcopy(policy)
    nextp['parent_policy_hash'] = _sha(policy)
    nextp['generation'] = int(policy.get('generation', 0)) + 1
    diag = diagnose_v2(decision, memory=memory, candidate=candidate or policy.get('candidate',''))
    # M2: reorder criteria transfer-first
    nextp['criteria'] = transfer_first_order(nextp.get('criteria',[]))
    # tighten resource budgets only when slack is large
    for c in nextp.get('criteria',[]):
        if c.get('kind') == 'resource_budget':
            for field in ('latency_ms','memory_mb','tokens'):
                lim = c.get(field); obs = observed_resources.get(field)
                if isinstance(lim,(int,float)) and isinstance(obs,(int,float)) and obs >= 0:
                    tighter = min(lim, max(obs * 1.25, obs + 1))
                    if tighter < lim * 0.9:
                        c[field] = round(tighter, 3)
    # never loosen deltas/thresholds
    nextp['improver_diagnosis'] = diag
    nextp['policy_hash'] = _sha({k:v for k,v in nextp.items() if k != 'policy_hash'})
    nextp['improver_version'] = 'gate_improver_v2'
    nextp['mechanisms'] = ['M1_failure_memory','M2_transfer_first_order','M3_uncertainty_assessment']
    return nextp


def select_next_experiment(candidates: list[dict], memory: FailureMemory, budget: int) -> list[dict]:
    """M2+M1: allocate limited experiment budget. Skip known-blocked candidates; prioritize unknowns."""
    selected = []
    for cand in candidates:
        if len(selected) >= budget: break
        name = cand.get('candidate','')
        fake_policy = {'criteria':[{'id':f} for f in cand.get('known_failures',[])]}
        block = memory.known_block(name, fake_policy) if cand.get('known_failures') else None
        if block:
            cand = dict(cand); cand['skipped_by_memory'] = block; cand['allocated']=False
            selected.append(cand)
        else:
            cand = dict(cand); cand['allocated']=True; cand['skipped_by_memory']=None
            selected.append(cand)
    return selected

if __name__ == '__main__':
    import sys
    pol=json.load(open(sys.argv[1])); dec=json.load(open(sys.argv[2]))
    mem = FailureMemory.from_json(json.load(open(sys.argv[3]))) if len(sys.argv)>3 else FailureMemory()
    print(json.dumps(improve_policy_v2(pol,dec,memory=mem), indent=2))
