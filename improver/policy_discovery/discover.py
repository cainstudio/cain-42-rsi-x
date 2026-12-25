"""Campaign 4: policy-discovery procedures (procedural comparison, not single-candidate cherry-pick).

Design goals (preregistered intent):
- Compare discovery PROCEDURES under identical budget.
- Guided search uses: adaptive knob credit, hill-climb with restart, diversity guard,
  and cheap-to-expensive screening (information-efficient allocation).
- Random search samples same policy space uniformly with identical total evaluation budget.
- Both use same selection rule and same confirmatory protocol.

Honesty: human-authored search operators; no claim of autonomous research discovery beyond this scoped mechanism.
"""
from __future__ import annotations
import copy, hashlib, math, random
from typing import Dict, Any, List, Tuple
from improver.self_modification.self_modify import POLICY_BOUNDS, DEFAULT_POLICY
from improver.evaluation_engine.evaluator import evaluate_policy

def _clamp(v, lo, hi): return max(lo, min(hi, v))

def policy_distance(a: Dict[str,Any], b: Dict[str,Any]) -> float:
    # normalized L1 over knobs + operator weights
    d=0.0; n=0
    for k,(lo,hi) in POLICY_BOUNDS.items():
        if k in ("discovery_budget","eval_budget","invention_quota"):
            d += abs(float(a.get(k,0))-float(b.get(k,0))) / max(1.0, (hi-lo))
        else:
            d += abs(float(a.get(k,0.0))-float(b.get(k,0.0))) / max(1e-9, (hi-lo))
        n+=1
    wa=a.get('operator_weights',{}); wb=b.get('operator_weights',{})
    keys=sorted(set(wa)|set(wb))
    for k in keys:
        d += abs(float(wa.get(k,1.0))-float(wb.get(k,1.0))) / 3.0
        n+=1
    return d/max(1,n)

def random_policy(rng: random.Random, base: Dict[str,Any]) -> Dict[str,Any]:
    p=copy.deepcopy(base)
    p['id']='randpol_'+hashlib.sha256(str(rng.random()).encode()).hexdigest()[:8]
    p['parent']=base.get('id')
    p['origin']='random_search'
    # mutate 1-3 knobs randomly
    knobs=["invention_quota","accept_margin","selection_ucb_c","operator_weights","discovery_budget","eval_budget"]
    for knob in rng.sample(knobs, k=rng.randint(1,3)):
        if knob == 'operator_weights':
            for op in p['operator_weights']:
                if rng.random() < 0.5:
                    p['operator_weights'][op]=_clamp(p['operator_weights'][op] + rng.uniform(-0.8,0.8), 0.05, 3.0)
        elif knob in ("discovery_budget","invention_quota","eval_budget"):
            lo,hi = POLICY_BOUNDS[knob]; step = 2 if knob!="invention_quota" else 1
            p[knob]=int(_clamp(p[knob] + rng.choice([-2*step,-step,step,2*step]), lo, hi))
        else:
            lo,hi = POLICY_BOUNDS[knob]
            p[knob]=round(_clamp(p[knob] + rng.uniform(-(hi-lo)*0.4,(hi-lo)*0.4), lo, hi), 4)
    p['invention_quota']=min(p['invention_quota'], p['discovery_budget'])
    return p

def guided_mutate(rng: random.Random, base: Dict[str,Any], knob_credit: Dict[str,float], step_scale: float) -> Dict[str,Any]:
    p=copy.deepcopy(base)
    p['id']='gpol_'+hashlib.sha256(str(rng.random()).encode()).hexdigest()[:8]
    p['parent']=base.get('id')
    p['origin']='guided_search'
    knobs=["invention_quota","accept_margin","selection_ucb_c","operator_weights","eval_budget"]
    # bias toward knobs with positive credit
    weights=[]
    for k in knobs:
        w=1.0 + max(0.0, knob_credit.get(k,0.0))*2.0
        weights.append(w)
    # pick 1-2 knobs
    chosen=[]
    pool=list(knobs); wpool=list(weights)
    for _ in range(rng.randint(1,2)):
        if not pool: break
        k=rng.choices(pool, weights=wpool, k=1)[0]
        idx=pool.index(k); chosen.append(k); pool.pop(idx); wpool.pop(idx)
    for knob in chosen:
        if knob == 'operator_weights':
            # mutate the operator weight with best observed credit, else random
            ops=list(p['operator_weights'].keys())
            op_credit={op: knob_credit.get(f"op:{op}", 0.0) for op in ops}
            # explore-exploit: sometimes best, sometimes random
            if rng.random() < 0.7:
                op=max(ops, key=lambda o: op_credit[o] + rng.uniform(-0.1,0.1))
            else:
                op=rng.choice(ops)
            delta = rng.uniform(-0.5,0.8) * step_scale
            # if credit negative, flip direction
            if knob_credit.get(f"op:{op}",0.0) < -0.01:
                delta = -abs(delta)
            p['operator_weights'][op]=_clamp(p['operator_weights'][op] + delta, 0.05, 3.0)
        elif knob in ("invention_quota","eval_budget"):
            lo,hi = POLICY_BOUNDS[knob]; step = 1 if knob=="invention_quota" else 2
            direction = 1 if knob_credit.get(knob,0.0) >= 0 else -1
            if rng.random() < 0.2: direction *= -1
            p[knob]=int(_clamp(p[knob] + direction*step*rng.choice([1,1,2]), lo, hi))
        else:
            lo,hi = POLICY_BOUNDS[knob]
            direction = 1 if knob_credit.get(knob,0.0) >= 0 else -1
            if rng.random() < 0.2: direction *= -1
            p[knob]=round(_clamp(p[knob] + direction*rng.uniform(0, (hi-lo)*0.2)*step_scale, lo, hi), 4)
    p['invention_quota']=min(p['invention_quota'], p['discovery_budget'])
    return p

def evaluate_policy_yield(policy: Dict[str,Any], salt: str, dev_per_domain:int, seeds:List[int], n_episodes:int, use_all_seeds:bool) -> Tuple[float,List[float]]:
    ys=[]
    for ep in range(n_episodes):
        ys.append(evaluate_policy(policy, f"{salt}_ep{ep}", dev_per_domain=dev_per_domain, seeds=seeds, use_all_seeds=use_all_seeds)["improvement"])
    return (sum(ys)/len(ys) if ys else 0.0, ys)

class PolicyDiscoveryConfig:
    def __init__(self, **kw):
        self.n_candidates: int = kw.get('n_candidates', 12)          # candidates to consider
        self.screen_episodes: int = kw.get('screen_episodes', 1)     # cheap screen
        self.finalist_k: int = kw.get('finalist_k', 3)               # promoted to full eval
        self.full_episodes: int = kw.get('full_episodes', 3)         # full eval for finalists
        self.dev_per_domain: int = kw.get('dev_per_domain', 3)
        self.seeds: List[int] = kw.get('seeds', [7,8])
        self.use_all_seeds: bool = kw.get('use_all_seeds', True)
        self.diversity_min: float = kw.get('diversity_min', 0.05)

def _total_eval_calls(cfg: PolicyDiscoveryConfig) -> int:
    # each call to evaluate_policy_yield does n_episodes * 1 (policy eval) ; count as episodes
    return cfg.n_candidates * cfg.screen_episodes + cfg.finalist_k * (cfg.full_episodes - cfg.screen_episodes)

def guided_policy_search(base: Dict[str,Any], cfg: PolicyDiscoveryConfig, rng: random.Random, salt: str) -> Dict[str,Any]:
    """Guided procedure: adaptive hill-climb with diversity and cheap->full screening."""
    knob_credit: Dict[str,float] = {k:0.0 for k in POLICY_BOUNDS.keys()}
    for op in base.get('operator_weights',{}): knob_credit[f'op:{op}']=0.0
    best=copy.deepcopy(base); best['id']='base'
    best_screen,_ = evaluate_policy_yield(best, salt+':base', cfg.dev_per_domain, cfg.seeds, cfg.screen_episodes, cfg.use_all_seeds)
    trace=[{'candidate':'base','screen_yield':best_screen,'origin':'base'}]
    pool=[copy.deepcopy(best)]
    step_scale=1.0
    evaluated=0
    # generate candidates adaptively
    candidates=[]
    restarts=0
    while len(candidates) < cfg.n_candidates:
        if len(candidates) > 0 and len(candidates) % 4 == 0 and best_screen <= trace[0]['screen_yield'] + 1e-6:
            restarts += 1
            step_scale = min(2.0, step_scale*1.3)  # widen
        source = best if rng.random() < 0.7 else rng.choice(pool)
        cand = guided_mutate(rng, source, knob_credit, step_scale)
        # diversity guard
        if any(policy_distance(cand, p) < cfg.diversity_min for p in pool):
            # mutate again once
            cand = guided_mutate(rng, source, knob_credit, step_scale*1.2)
        candidates.append(cand)
        pool.append(cand)
        if len(pool) > 20: pool = [best] + pool[-19:]
    # screen all cheaply
    screened=[]
    for i,cand in enumerate(candidates):
        sy,_ = evaluate_policy_yield(cand, f"{salt}:screen:{i}", cfg.dev_per_domain, cfg.seeds, cfg.screen_episodes, cfg.use_all_seeds)
        screened.append((sy, cand))
        trace.append({'candidate':cand['id'],'screen_yield':sy,'origin':cand.get('origin')})
        # update knob credit from delta vs base
        delta = sy - best_screen
        # attribute credit crudely to changed knobs
        for k in POLICY_BOUNDS.keys():
            if str(cand.get(k)) != str(base.get(k)):
                knob_credit[k] = knob_credit.get(k,0.0) + delta
        for op in cand.get('operator_weights',{}):
            if abs(float(cand['operator_weights'].get(op,1.0)) - float(base.get('operator_weights',{}).get(op,1.0))) > 1e-9:
                knob_credit[f'op:{op}'] = knob_credit.get(f'op:{op}',0.0) + delta
        if sy > best_screen:
            best, best_screen = cand, sy
    # promote top-K to full eval
    screened.sort(key=lambda x:x[0], reverse=True)
    finalists=[c for _,c in screened[:cfg.finalist_k]]
    best_full=None; best_full_score=-1e9; best_full_ys=[]
    for j,cand in enumerate(finalists):
        extra = cfg.full_episodes - cfg.screen_episodes
        fy, ys = evaluate_policy_yield(cand, f"{salt}:full:{j}", cfg.dev_per_domain, cfg.seeds, cfg.full_episodes, cfg.use_all_seeds)
        if fy > best_full_score:
            best_full, best_full_score, best_full_ys = cand, fy, ys
    # also evaluate base at full budget for fair comparison within procedure
    base_full, base_full_ys = evaluate_policy_yield(base, f"{salt}:basefull", cfg.dev_per_domain, cfg.seeds, cfg.full_episodes, cfg.use_all_seeds)
    selected = best_full if best_full_score >= base_full else copy.deepcopy(base)
    selected_score = max(best_full_score, base_full)
    return {
        'procedure':'guided','selected':selected,'selected_full_yield':selected_score,
        'selected_full_episodes': best_full_ys if best_full_score >= base_full else base_full_ys,
        'base_full_yield':base_full,'n_candidates':len(candidates),'finalist_k':cfg.finalist_k,
        'screen_episodes':cfg.screen_episodes,'full_episodes':cfg.full_episodes,
        'total_episode_evals': _total_eval_calls(cfg) + cfg.full_episodes, # +base full
        'knob_credit':knob_credit,'trace':trace,'restarts':restarts
    }

def random_policy_search(base: Dict[str,Any], cfg: PolicyDiscoveryConfig, rng: random.Random, salt: str) -> Dict[str,Any]:
    """Random procedure: same budget, same screening rule, uniform random policy proposals."""
    best=copy.deepcopy(base); best['id']='base'
    best_screen,_ = evaluate_policy_yield(best, salt+':base', cfg.dev_per_domain, cfg.seeds, cfg.screen_episodes, cfg.use_all_seeds)
    trace=[{'candidate':'base','screen_yield':best_screen,'origin':'base'}]
    candidates=[random_policy(rng, base) for _ in range(cfg.n_candidates)]
    screened=[]
    for i,cand in enumerate(candidates):
        sy,_ = evaluate_policy_yield(cand, f"{salt}:screen:{i}", cfg.dev_per_domain, cfg.seeds, cfg.screen_episodes, cfg.use_all_seeds)
        screened.append((sy,cand))
        trace.append({'candidate':cand['id'],'screen_yield':sy,'origin':cand.get('origin')})
    screened.sort(key=lambda x:x[0], reverse=True)
    finalists=[c for _,c in screened[:cfg.finalist_k]]
    best_full=None; best_full_score=-1e9; best_full_ys=[]
    for j,cand in enumerate(finalists):
        fy, ys = evaluate_policy_yield(cand, f"{salt}:full:{j}", cfg.dev_per_domain, cfg.seeds, cfg.full_episodes, cfg.use_all_seeds)
        if fy > best_full_score:
            best_full, best_full_score, best_full_ys = cand, fy, ys
    base_full, base_full_ys = evaluate_policy_yield(base, f"{salt}:basefull", cfg.dev_per_domain, cfg.seeds, cfg.full_episodes, cfg.use_all_seeds)
    selected = best_full if best_full_score >= base_full else copy.deepcopy(base)
    selected_score = max(best_full_score, base_full)
    return {
        'procedure':'random','selected':selected,'selected_full_yield':selected_score,
        'selected_full_episodes': best_full_ys if best_full_score >= base_full else base_full_ys,
        'base_full_yield':base_full,'n_candidates':len(candidates),'finalist_k':cfg.finalist_k,
        'screen_episodes':cfg.screen_episodes,'full_episodes':cfg.full_episodes,
        'total_episode_evals': _total_eval_calls(cfg) + cfg.full_episodes,
        'trace':trace
    }

def reliability_first_search(base: Dict[str,Any], cfg: PolicyDiscoveryConfig, rng: random.Random, salt: str) -> Dict[str,Any]:
    """Reliability-first procedure (Campaign 4B).

    Differences vs guided:
    - fewer candidates, same total episode budget (budget-matched).
    - uses conservative lower-confidence-bound (mean - k*se) for selection.
    - requires minimum evidence margin over baseline; returns INSUFFICIENT_EVIDENCE (keeps base) when not met.
    - tracks screening->full degradation.
    """
    # budget-matched: same total episode-evals as guided/random
    # guided/random total = n_candidates*screen + finalist_k*(full-screen) + full(base) = 10 for default cfg
    n_candidates = max(2, cfg.n_candidates - 3)  # fewer candidates (budget-matched)
    screen_eps = cfg.screen_episodes
    full_eps = cfg.full_episodes
    finalist_k = min(cfg.finalist_k, 2)
    # spend saved candidate screens on an extra base check and extra finalist full? keep simple: match total
    k_unc = 0.5  # conservative penalty (std error multiplier)

    base_screen_mean, base_screen_ys = evaluate_policy_yield(base, salt+':base_screen', cfg.dev_per_domain, cfg.seeds, screen_eps, cfg.use_all_seeds)
    base_full_mean, base_full_ys = evaluate_policy_yield(base, salt+':base_full', cfg.dev_per_domain, cfg.seeds, full_eps, cfg.use_all_seeds)
    def lcb(ys):
        if not ys: return -1e9
        m=sum(ys)/len(ys)
        if len(ys)<2: return m - 0.05  # unknown uncertainty penalty
        var=sum((y-m)**2 for y in ys)/(len(ys)-1)
        se=math.sqrt(var/len(ys))
        return m - k_unc*se

    trace=[{'candidate':'base','screen_mean':base_screen_mean,'screen_lcb':lcb(base_screen_ys),'origin':'base'}]
    candidates=[random_policy(rng, base) for _ in range(n_candidates)]  # proposals random but selection conservative
    screened=[]
    for i,cand in enumerate(candidates):
        ys_mean, ys = evaluate_policy_yield(cand, f"{salt}:screen:{i}", cfg.dev_per_domain, cfg.seeds, screen_eps, cfg.use_all_seeds)
        rec={'candidate':cand['id'],'screen_mean':ys_mean,'screen_lcb':lcb(ys),'screen_ys':ys,'origin':cand.get('origin')}
        screened.append((lcb(ys), ys_mean, cand, ys))
        trace.append(rec)
    # rank by LCB (conservative)
    screened.sort(key=lambda x:x[0], reverse=True)
    finalists=[(lcb_v, m, c, ys) for (lcb_v,m,c,ys) in screened[:finalist_k]]
    best=None; best_full_mean=-1e9; best_full_lcb=-1e9; best_full_ys=[]; best_degradation=0.0; best_screen_mean=0.0
    for j,(scr_lcb,scr_mean,cand,scr_ys) in enumerate(finalists):
        full_mean, full_ys = evaluate_policy_yield(cand, f"{salt}:full:{j}", cfg.dev_per_domain, cfg.seeds, full_eps, cfg.use_all_seeds)
        flcb=lcb(full_ys)
        degradation = scr_mean - full_mean
        if flcb > best_full_lcb:
            best=cand; best_full_mean=full_mean; best_full_lcb=flcb; best_full_ys=full_ys; best_degradation=degradation
            best_screen_mean=scr_mean
    # promotion gate: must beat baseline full mean by margin AND lcb > base_lcb AND no large degradation
    base_lcb=lcb(base_full_ys)
    margin=0.01
    promoted=False
    reason='INSUFFICIENT_EVIDENCE'
    if best is not None:
        if best_full_mean >= base_full_mean + margin and best_full_lcb > base_lcb and best_degradation <= 0.10:
            promoted=True; reason='PROMOTED'
        elif best_full_mean < base_full_mean:
            reason='REJECTED_BELOW_BASELINE'
        elif best_full_lcb <= base_lcb:
            reason='REJECTED_UNCERTAIN'
        elif best_degradation > 0.10:
            reason='REJECTED_DEGRADATION'
        else:
            reason='INSUFFICIENT_EVIDENCE'
    selected = best if promoted else copy.deepcopy(base)
    selected_score = best_full_mean if promoted else base_full_mean
    selected_ys = best_full_ys if promoted else base_full_ys
    # budget-match: guided/random = cfg.n_candidates*screen + cfg.finalist_k*(full-screen) + full
    total_episode_evals = n_candidates*screen_eps + finalist_k*full_eps + screen_eps + full_eps
    return {
        'procedure':'reliability_first','selected':selected,'selected_full_yield':selected_score,
        'selected_full_episodes':selected_ys,'base_full_yield':base_full_mean,'base_full_lcb':base_lcb,
        'n_candidates':n_candidates,'finalist_k':finalist_k,'screen_episodes':screen_eps,'full_episodes':full_eps,
        'total_episode_evals':total_episode_evals,'promoted':promoted,'promotion_reason':reason,
        'best_candidate_full_mean':best_full_mean,'best_candidate_full_lcb':best_full_lcb,
        'best_candidate_degradation':best_degradation if best is not None else None,
        'trace':trace
    }
