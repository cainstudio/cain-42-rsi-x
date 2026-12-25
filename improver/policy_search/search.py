from __future__ import annotations
import copy, math, random, statistics
from typing import Dict, Any, List, Callable, Tuple
from .space import random_policy, mutate_guided, policy_fingerprint, SPACE

def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def stdev(xs): return statistics.pstdev(xs) if len(xs)>1 else 0.0

def evaluate_policy_yield(eval_policy_fn, policy, salt, seeds, use_all_seeds=True, dev_per_domain=3):
    """One evaluation unit: run evaluate_policy and return improvement (yield)."""
    r = eval_policy_fn(policy, salt, dev_per_domain=dev_per_domain, seeds=seeds, use_all_seeds=use_all_seeds)
    return float(r["improvement"])

class RandomSearchPolicyDiscovery:
    """Baseline: uniform random candidates from same policy space, same total eval budget.
    Selects best by mean yield over screening episodes (identical protocol to guided)."""
    name = "random_search"
    def __init__(self, eval_policy_fn, seeds, use_all_seeds=True):
        self.eval_policy_fn=eval_policy_fn; self.seeds=seeds; self.use_all_seeds=use_all_seeds
    def run(self, base_policy, rng, salt_prefix, n_candidates, episodes_per_candidate, confirm_episodes=2) -> Dict[str,Any]:
        # Total budget = n_candidates * episodes_per_candidate + confirm_episodes * n_survivors? No.
        # For fairness: total episode-evals fixed = budget_total. We split into screen + confirm.
        # Simple: evaluate each candidate on episodes_per_candidate episodes, pick best by mean.
        # Then confirm top1 on confirm_episodes fresh episodes. Total = n_candidates*episodes_per_candidate + confirm_episodes.
        rows=[]
        for i in range(n_candidates):
            cand = random_policy(rng, base_policy, f"rand_c{i}")
            ys=[]
            for e in range(episodes_per_candidate):
                ys.append(evaluate_policy_yield(self.eval_policy_fn, cand, f"{salt_prefix}_scr_{i}_{e}", self.seeds, self.use_all_seeds))
            rows.append({"policy":cand,"screen_mean":mean(ys),"screen_std":stdev(ys),"screen_ys":ys,"origin":"random_search"})
        # select best by screen mean
        best=max(rows, key=lambda r:r['screen_mean'])
        # confirm on fresh episodes
        conf_ys=[]
        for e in range(confirm_episodes):
            conf_ys.append(evaluate_policy_yield(self.eval_policy_fn, best['policy'], f"{salt_prefix}_conf_{e}", self.seeds, self.use_all_seeds))
        best['confirm_mean']=mean(conf_ys); best['confirm_ys']=conf_ys
        return {"method":self.name,"n_candidates":n_candidates,"episodes_per_candidate":episodes_per_candidate,
                "confirm_episodes":confirm_episodes,"total_episode_evals":n_candidates*episodes_per_candidate+confirm_episodes,
                "actual_screen_evals":n_candidates*episodes_per_candidate,
                "selected":best['policy']['id'],"selected_screen_mean":best['screen_mean'],"selected_confirm_mean":best['confirm_mean'],
                "n_candidates_evaluated":len(rows),
                "candidates":[{k:v for k,v in r.items() if k!='policy'}|{"policy_id":r['policy']['id']} for r in rows],
                "selected_policy":best['policy']}

class GuidedPolicyDiscovery:
    """Guided: successive-halving screen + uncertainty-aware ranking + adaptive knob credit + diversity.
    Same total episode-eval budget as random baseline."""
    name = "guided_c4"
    def __init__(self, eval_policy_fn, seeds, use_all_seeds=True):
        self.eval_policy_fn=eval_policy_fn; self.seeds=seeds; self.use_all_seeds=use_all_seeds
    def run(self, base_policy, rng, salt_prefix, n_candidates, episodes_per_candidate, confirm_episodes=2) -> Dict[str,Any]:
        # Budget match: total = n_candidates * episodes_per_candidate + confirm_episodes (same formula).
        # We spend budget via successive halving: 
        #   round 1: evaluate all n_candidates on 1 episode each
        #   round 2: evaluate top half on +1 episode each (cumulative 2)
        #   etc until budget for screening exhausted. This allows more candidates for same total.
        # To keep total equal: n_candidates*episodes_per_candidate is the screening budget.
        # With successive halving, we can start with more candidates but fewer episodes each.
        # For simplicity/defensibility: use same n_candidates but allocate episodes as 1 + (rest on survivors).
        # Implement: screen all on 1 ep, keep top ceil(n/2) for remaining episodes, pick best by conservative score.
        knob_credits={} # knob -> list of deltas
        rows=[]
        seen=set()
        generated=0
        attempts=0
        # generate diverse candidates
        while generated < n_candidates and attempts < n_candidates*5:
            attempts+=1
            cid=f"guided_c{generated}"
            cand = mutate_guided(rng, base_policy, cid, knob_credits if knob_credits else None)
            fp=policy_fingerprint(cand)
            if fp in seen: continue
            seen.add(fp); generated+=1
            rows.append({"policy":cand,"ys":[],"origin":"guided_c4","mutated_knobs":cand.get('mutated_knobs',[])})
        # if diversity filter exhausted, fill with random
        while len(rows) < n_candidates:
            i=len(rows)
            cand=random_policy(rng, base_policy, f"guided_fill_{i}")
            rows.append({"policy":cand,"ys":[],"origin":"guided_fill","mutated_knobs":[]})

        # successive halving schedule
        # total screening budget = n_candidates * episodes_per_candidate
        budget=n_candidates*episodes_per_candidate
        # round 1: 1 episode for all
        active=list(range(len(rows)))
        ep=0
        def eval_one(idx, ep_idx):
            y=evaluate_policy_yield(self.eval_policy_fn, rows[idx]['policy'], f"{salt_prefix}_scr_{idx}_{ep_idx}", self.seeds, self.use_all_seeds)
            rows[idx]['ys'].append(y)
            # update knob credits
            for k in rows[idx].get('mutated_knobs',[]):
                knob_credits.setdefault(k,[]).append(y)
            return y
        # round 1
        for idx in active:
            if budget<=0: break
            eval_one(idx, ep); budget-=1
        ep+=1
        # subsequent rounds: keep top half by conservative score, give 1 more episode
        while budget>0 and len(active)>1:
            # rank active by conservative score (mean - 0.5*stderr)
            def score(idx):
                ys=rows[idx]['ys']; m=mean(ys); s=stdev(ys) if len(ys)>1 else 0.0
                return m - 0.5*s
            active_sorted=sorted(active, key=score, reverse=True)
            keep=max(1, math.ceil(len(active_sorted)/2))
            active=active_sorted[:keep]
            # allocate one more episode to each active if budget allows
            for idx in active:
                if budget<=0: break
                eval_one(idx, ep); budget-=1
            ep+=1
            # if all got an episode this round but budget remains, continue (next round will halve again)
        # spend any remaining budget on current best active candidate (preserves exact budget match)
        while budget>0 and active:
            def score2(idx):
                ys=rows[idx]['ys']; m=mean(ys); s=stdev(ys) if len(ys)>1 else 0.0
                return m - 0.5*s
            best_active=max(active, key=score2)
            eval_one(best_active, ep); budget-=1; ep+=1
        # final selection: conservative score among those with most evals
        def final_score(idx):
            ys=rows[idx]['ys']; m=mean(ys); s=stdev(ys) if len(ys)>1 else 0.0
            return m - 0.5*s
        # consider candidates that were evaluated
        evaluated=[i for i in range(len(rows)) if rows[i]['ys']]
        best_idx=max(evaluated, key=final_score)
        best=rows[best_idx]
        # confirm on fresh episodes (same confirm budget)
        conf_ys=[]
        for e in range(confirm_episodes):
            conf_ys.append(evaluate_policy_yield(self.eval_policy_fn, best['policy'], f"{salt_prefix}_conf_{e}", self.seeds, self.use_all_seeds))
        best['confirm_mean']=mean(conf_ys); best['confirm_ys']=conf_ys
        # summarize
        cand_summaries=[]
        for i,r in enumerate(rows):
            ys=r['ys']
            cand_summaries.append({"policy_id":r['policy']['id'],"n_evals":len(ys),"screen_mean":mean(ys),"screen_std":stdev(ys),"conservative":mean(ys)-0.5*(stdev(ys) if len(ys)>1 else 0.0),"mutated_knobs":r.get('mutated_knobs',[]),"origin":r.get('origin')})
        return {"method":self.name,"n_candidates":n_candidates,"episodes_per_candidate":episodes_per_candidate,
                "confirm_episodes":confirm_episodes,"total_episode_evals":n_candidates*episodes_per_candidate+confirm_episodes,
                "actual_screen_evals":sum(len(r['ys']) for r in rows),
                "selected":best['policy']['id'],"selected_screen_mean":mean(best['ys']),"selected_confirm_mean":best['confirm_mean'],
                "n_candidates_evaluated":len(evaluated),"knob_credits":{k:mean(v) for k,v in knob_credits.items()},
                "candidates":cand_summaries,"selected_policy":best['policy']}

class ConservativeLCBDiscovery:
    """Baseline D: equal screening for all candidates (no halving), select by lower confidence bound.
    LCB = mean - z*stderr/sqrt(n). More conservative when evidence is thin."""
    name = "conservative_lcb"
    def __init__(self, eval_policy_fn, seeds, use_all_seeds=True, z=1.0):
        self.eval_policy_fn=eval_policy_fn; self.seeds=seeds; self.use_all_seeds=use_all_seeds; self.z=z
    def run(self, base_policy, rng, salt_prefix, n_candidates, episodes_per_candidate, confirm_episodes=2) -> Dict[str,Any]:
        rows=[]
        for i in range(n_candidates):
            cand = random_policy(rng, base_policy, f"lcb_c{i}")
            ys=[]
            for e in range(episodes_per_candidate):
                ys.append(evaluate_policy_yield(self.eval_policy_fn, cand, f"{salt_prefix}_scr_{i}_{e}", self.seeds, self.use_all_seeds))
            m=mean(ys); s=stdev(ys) if len(ys)>1 else 0.0; se=s/math.sqrt(len(ys)) if ys else 0.0
            rows.append({"policy":cand,"screen_mean":m,"screen_std":s,"screen_lcb":m-self.z*se,"screen_ys":ys,"origin":"random_search"})
        best=max(rows, key=lambda r:r['screen_lcb'])
        conf_ys=[]
        for e in range(confirm_episodes):
            conf_ys.append(evaluate_policy_yield(self.eval_policy_fn, best['policy'], f"{salt_prefix}_conf_{e}", self.seeds, self.use_all_seeds))
        best['confirm_mean']=mean(conf_ys); best['confirm_ys']=conf_ys
        return {"method":self.name,"n_candidates":n_candidates,"episodes_per_candidate":episodes_per_candidate,
                "confirm_episodes":confirm_episodes,"total_episode_evals":n_candidates*episodes_per_candidate+confirm_episodes,
                "actual_screen_evals":n_candidates*episodes_per_candidate,
                "selected":best['policy']['id'],"selected_screen_mean":best['screen_mean'],"selected_screen_lcb":best['screen_lcb'],
                "selected_confirm_mean":best['confirm_mean'],"n_candidates_evaluated":len(rows),
                "candidates":[{k:v for k,v in r.items() if k!='policy'}|{"policy_id":r['policy']['id']} for r in rows],
                "selected_policy":best['policy']}

class ReliabilityFirstDiscovery:
    """Campaign 4B candidate: reliability-first selection.
    - Equal minimum evidence floor for all candidates (no starvation).
    - Extra confirm budget allocated to top-K by LCB (adaptive allocation, budget-matched).
    - Ranks by conservative LCB with degradation penalty.
    - Promotion gate: returns INSUFFICIENT_EVIDENCE when evidence doesn't clear threshold.
    """
    name = "reliability_first_c4b"
    def __init__(self, eval_policy_fn, seeds, use_all_seeds=True, z=1.0, min_improvement=0.0):
        self.eval_policy_fn=eval_policy_fn; self.seeds=seeds; self.use_all_seeds=use_all_seeds; self.z=z
        self.min_improvement=min_improvement
    def run(self, base_policy, rng, salt_prefix, n_candidates, episodes_per_candidate, confirm_episodes=2) -> Dict[str,Any]:
        # Stage 1: equal floor screening for all candidates (1 episode minimum info per candidate)
        rows=[]
        seen=set()
        for i in range(n_candidates):
            cand = mutate_guided(rng, base_policy, f"rf_c{i}", None) if i>0 else copy.deepcopy(base_policy) | {"id":"rf_c0_base","origin":"baseline_copy"}
            # ensure dict merge compatibility
            if not isinstance(cand, dict):
                cand = random_policy(rng, base_policy, f"rf_c{i}")
            fp=policy_fingerprint(cand)
            # allow duplicates but note; prefer diversity
            attempts=0
            while fp in seen and attempts<10:
                cand=random_policy(rng, base_policy, f"rf_c{i}_r{attempts}"); fp=policy_fingerprint(cand); attempts+=1
            seen.add(fp)
            ys=[]
            for e in range(episodes_per_candidate):
                ys.append(evaluate_policy_yield(self.eval_policy_fn, cand, f"{salt_prefix}_scr_{i}_{e}", self.seeds, self.use_all_seeds))
            rows.append({"policy":cand,"ys":ys,"origin":cand.get('origin','unknown')})
        # Stage 2: allocate confirm_episodes budget to top-K candidates by LCB (adaptive but budget-matched total)
        # total budget already fixed = n_candidates*episodes_per_candidate + confirm_episodes
        # We split confirm_episodes across top 2 finalists (or 1) for better reliability estimate.
        def lcb_of(ys):
            m=mean(ys); s=stdev(ys) if len(ys)>1 else 0.0; se=s/math.sqrt(len(ys)) if ys else 0.0
            return m-self.z*se, m, s
        scored=[]
        for r in rows:
            lcb,m,s=lcb_of(r['ys']); scored.append((lcb,m,s,r))
        scored.sort(key=lambda x:x[0], reverse=True)
        k=min(2,len(scored)) if confirm_episodes>=2 else 1
        # distribute confirm episodes round-robin among top-k
        conf_ys={id(scored[i][3]):[] for i in range(k)}
        for e in range(confirm_episodes):
            idx = i = e % k
            r=scored[idx][3]
            y=evaluate_policy_yield(self.eval_policy_fn, r['policy'], f"{salt_prefix}_conf_{idx}_{e}", self.seeds, self.use_all_seeds)
            conf_ys[id(r)].append(y)
        # final ranking: combine screen+confirm evidence for finalists; others keep screen only
        finalists=[]
        for rank,(lcb,m,s,r) in enumerate(scored[:k]):
            all_ys=r['ys']+conf_ys[id(r)]
            flcb,fm,fs=lcb_of(all_ys)
            # degradation penalty: if confirm mean much lower than screen mean
            screen_m=mean(r['ys']); conf_m=mean(conf_ys[id(r)]) if conf_ys[id(r)] else screen_m
            degradation = max(0.0, screen_m - conf_m)
            adjusted = flcb - 0.5*degradation
            finalists.append({"policy":r['policy'],"all_ys":all_ys,"screen_mean":screen_m,"confirm_mean":conf_m,"mean":fm,"std":fs,"lcb":flcb,"degradation":degradation,"adjusted_score":adjusted,"ys_screen":r['ys'],"ys_confirm":conf_ys[id(r)]})
        best=max(finalists, key=lambda x:x['adjusted_score'])
        # promotion gate
        # require: adjusted_score > min_improvement AND confirm_mean >= screen_mean - tolerance AND enough evidence
        tol=0.05
        gate_reasons=[]
        if best['adjusted_score'] <= self.min_improvement: gate_reasons.append('adjusted_score_below_min_improvement')
        if best['confirm_mean'] < best['screen_mean'] - tol: gate_reasons.append('confirm_degradation_exceeds_tolerance')
        if len(best['all_ys']) < 3: gate_reasons.append('insufficient_evidence')
        promotion_decision = "INSUFFICIENT_EVIDENCE" if gate_reasons else "CANDIDATE_PASSES_DEV_GATE"
        return {"method":self.name,"n_candidates":n_candidates,"episodes_per_candidate":episodes_per_candidate,
                "confirm_episodes":confirm_episodes,"total_episode_evals":n_candidates*episodes_per_candidate+confirm_episodes,
                "actual_screen_evals":n_candidates*episodes_per_candidate,
                "selected":best['policy']['id'],"selected_screen_mean":best['screen_mean'],"selected_confirm_mean":best['confirm_mean'],
                "selected_lcb":best['lcb'],"selected_adjusted_score":best['adjusted_score'],"selected_degradation":best['degradation'],
                "promotion_decision":promotion_decision,"promotion_gate_reasons":gate_reasons,
                "n_candidates_evaluated":len(rows),"n_finalists":k,
                "candidates":[{"policy_id":r['policy']['id'],"screen_mean":mean(r['ys']),"screen_std":stdev(r['ys']) if len(r['ys'])>1 else 0.0,"n_evals":len(r['ys']),"origin":r.get('origin')} for r in rows],
                "finalists":[{k:v for k,v in f.items() if k!='policy'}|{"policy_id":f['policy']['id']} for f in finalists],
                "selected_policy":best['policy']}

class FailureConditionedDiscovery:
    """C4C v1: informed by prior failure history.
    Lessons encoded (from C3/C4/C4B dev artifacts):
    - random/guided successive-halving had large winner's curse / no advantage.
    - equal-floor screening + conservative LCB showed best dev signal.
    - confirm degradation is a warning signal.
    Therefore: equal floor for all candidates, LCB ranking, full confirm budget on top1,
    explicit degradation gate, and INSUFFICIENT_EVIDENCE when unstable.
    """
    name = "failure_conditioned_c4c"
    def __init__(self, eval_policy_fn, seeds, use_all_seeds=True, z=1.0, max_degradation=0.05, min_lcb=0.0):
        self.eval_policy_fn=eval_policy_fn; self.seeds=seeds; self.use_all_seeds=use_all_seeds
        self.z=z; self.max_degradation=max_degradation; self.min_lcb=min_lcb
    def run(self, base_policy, rng, salt_prefix, n_candidates, episodes_per_candidate, confirm_episodes=2) -> Dict[str,Any]:
        rows=[]
        seen=set()
        for i in range(n_candidates):
            # include base policy copy as candidate 0 (conservative anchor)
            if i==0:
                cand = copy.deepcopy(base_policy); cand['id']='fc_base'; cand['origin']='baseline_anchor'
            else:
                cand = mutate_guided(rng, base_policy, f"fc_c{i}", None)
            fp=policy_fingerprint(cand); attempts=0
            while fp in seen and attempts<10:
                cand=random_policy(rng, base_policy, f"fc_c{i}_r{attempts}"); fp=policy_fingerprint(cand); attempts+=1
            seen.add(fp)
            ys=[]
            for e in range(episodes_per_candidate):
                ys.append(evaluate_policy_yield(self.eval_policy_fn, cand, f"{salt_prefix}_scr_{i}_{e}", self.seeds, self.use_all_seeds))
            m=mean(ys); s=stdev(ys) if len(ys)>1 else 0.0; se=s/math.sqrt(len(ys)) if ys else 0.0
            rows.append({"policy":cand,"screen_mean":m,"screen_std":s,"screen_lcb":m-self.z*se,"screen_ys":ys,"origin":cand.get('origin')})
        best=max(rows, key=lambda r:r['screen_lcb'])
        conf_ys=[]
        for e in range(confirm_episodes):
            conf_ys.append(evaluate_policy_yield(self.eval_policy_fn, best['policy'], f"{salt_prefix}_conf_{e}", self.seeds, self.use_all_seeds))
        conf_mean=mean(conf_ys)
        degradation = max(0.0, best['screen_mean'] - conf_mean)
        all_ys=best['screen_ys']+conf_ys
        m_all=mean(all_ys); s_all=stdev(all_ys) if len(all_ys)>1 else 0.0; se_all=s_all/math.sqrt(len(all_ys))
        final_lcb=m_all - self.z*se_all
        reasons=[]
        if final_lcb <= self.min_lcb: reasons.append('lcb_below_min')
        if degradation > self.max_degradation: reasons.append('confirm_degradation_exceeds_max')
        if len(all_ys) < 4: reasons.append('insufficient_evidence')
        decision='INSUFFICIENT_EVIDENCE' if reasons else 'CANDIDATE_PASSES_DEV_GATE'
        return {"method":self.name,"n_candidates":n_candidates,"episodes_per_candidate":episodes_per_candidate,
                "confirm_episodes":confirm_episodes,"total_episode_evals":n_candidates*episodes_per_candidate+confirm_episodes,
                "actual_screen_evals":n_candidates*episodes_per_candidate,
                "selected":best['policy']['id'],"selected_screen_mean":best['screen_mean'],"selected_screen_lcb":best['screen_lcb'],
                "selected_confirm_mean":conf_mean,"selected_final_lcb":final_lcb,"selected_degradation":degradation,
                "promotion_decision":decision,"promotion_gate_reasons":reasons,
                "n_candidates_evaluated":len(rows),
                "candidates":[{k:v for k,v in r.items() if k!='policy'}|{"policy_id":r['policy']['id']} for r in rows],
                "selected_policy":best['policy']}
