"""Deterministic evaluation engine (stdlib-only).

Tasks: budgeted best-arm identification over noisy candidates (3 domains differ in noise/structure).
A mechanism is a dict describing a search strategy; the solver uses it to pick a candidate under a fixed oracle-call budget.
Score = mean normalized quality over tasks. All randomness is seeded.
"""
from __future__ import annotations
import hashlib, math, random
from dataclasses import dataclass, asdict
from typing import Dict, List, Any, Tuple

DOMAINS = ("REPAIR", "MATH", "CAUSAL")  # original synthetic family
TRANSFER_DOMAINS = ("SCHED", "ROUTE")  # genuinely different task family (different structure)

def _rng(*parts) -> random.Random:
    h = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return random.Random(int.from_bytes(h[:8], "big"))

@dataclass
class Task:
    uid: str
    domain: str
    n: int
    qualities: List[float]   # hidden true qualities in [0,1]
    noise: float             # bernoulli noise scale
    budget: int

def make_task(domain: str, salt: str, split: str, idx: int, budget: int = 16) -> Task:
    r = _rng("task", domain, salt, split, idx)
    if domain in ("REPAIR","MATH","CAUSAL"):
        n = {"REPAIR": 24, "MATH": 32, "CAUSAL": 20}[domain]
        # structured qualities: one good, some medium, rest low
        base = [r.random() * 0.3 for _ in range(n)]
        best = r.randrange(n)
        base[best] = 0.85 + r.random() * 0.15
        for j in r.sample(range(n), k=max(2, n//6)):
            base[j] = max(base[j], 0.45 + r.random() * 0.25)
        noise = {"REPAIR": 0.25, "MATH": 0.35, "CAUSAL": 0.30}[domain]
    elif domain == "SCHED":
        # scheduling-like: many near-ties, two good arms, higher noise, different n
        n = 18
        base = [0.1 + r.random() * 0.25 for _ in range(n)]
        for j in r.sample(range(n), k=2):
            base[j] = 0.8 + r.random() * 0.2
        for j in r.sample(range(n), k=4):
            base[j] = max(base[j], 0.5 + r.random() * 0.15)
        noise = 0.45
    elif domain == "ROUTE":
        # routing-like: sparse rewards, one best, long tail
        n = 28
        base = [r.random() * 0.15 for _ in range(n)]
        best = r.randrange(n); base[best] = 0.9 + r.random()*0.1
        second = r.choice([i for i in range(n) if i!=best]); base[second] = 0.6 + r.random()*0.15
        noise = 0.2
    else:
        raise ValueError(domain)
    uid = hashlib.sha256(f"{domain}|{salt}|{split}|{idx}".encode()).hexdigest()[:16]
    return Task(uid, domain, n, base, noise, budget)

def make_transfer_task_suite(salt: str, split: str, per_domain: int, budget: int = 20) -> List[Task]:
    return [make_task(d, salt, split, i, budget) for d in TRANSFER_DOMAINS for i in range(per_domain)]

def make_task_suite(salt: str, split: str, per_domain: int, budget: int = 16) -> List[Task]:
    return [make_task(d, salt, split, i, budget) for d in DOMAINS for i in range(per_domain)]

class Oracle:
    def __init__(self, task: Task, rng: random.Random):
        self.task = task
        self.rng = rng
        self.used = 0
        self.cache: Dict[int, List[float]] = {}

    def pull(self, arm: int) -> float:
        if self.used >= self.task.budget:
            raise RuntimeError("BUDGET_EXCEEDED")
        self.used += 1
        q = self.task.qualities[arm]
        # noisy observation: bernoulli(q) with extra noise
        p = min(1.0, max(0.0, q + self.rng.uniform(-self.task.noise, self.task.noise) * 0.3))
        obs = 1.0 if self.rng.random() < p else 0.0
        self.cache.setdefault(arm, []).append(obs)
        return obs

def solve_task(task: Task, mechanism: Dict[str, Any], seed: int) -> Dict[str, Any]:
    """Run a mechanism on one task. Mechanism is a param dict; may also carry synthesized code string."""
    rng = _rng("eval", task.uid, seed, mechanism.get("id",""))
    oracle = Oracle(task, rng)
    n, B = task.n, task.budget
    # dispatch: synthesized program takes precedence
    if mechanism.get("kind") == "program" and mechanism.get("code"):
        choice = _run_program_mechanism(mechanism["code"], task, oracle, rng)
    else:
        choice = _run_param_mechanism(mechanism, task, oracle, rng)
    q = task.qualities[choice] if (choice is not None and 0 <= choice < n) else 0.0
    best = max(task.qualities)
    regret = best - q
    return {"uid": task.uid, "domain": task.domain, "choice": choice, "quality": q,
            "best": best, "regret": regret, "used": oracle.used, "budget": B,
            "normalized": q / best if best > 0 else 0.0}

def _run_param_mechanism(m: Dict[str, Any], task: Task, oracle: Oracle, rng: random.Random) -> int:
    n, B = task.n, task.budget
    strat = m.get("strategy", "epsilon_greedy")
    eps = float(m.get("epsilon", 0.2))
    ucb_c = float(m.get("ucb_c", 1.0))
    prior = float(m.get("prior", 0.5))
    warmup = max(1, int(m.get("warmup", 1)))
    # stats
    pulls = [0] * n
    wins = [0.0] * n
    def score(i):
        if pulls[i] == 0: return prior
        mean = wins[i] / pulls[i]
        if strat == "ucb":
            return mean + ucb_c * math.sqrt(math.log(max(1, oracle.used)) / pulls[i])
        return mean
    # warmup round-robin
    order = list(range(n))
    rng.shuffle(order)
    for i in order:
        if oracle.used >= B: break
        if pulls[i] < warmup:
            o = oracle.pull(i); pulls[i]+=1; wins[i]+=o
    # main loop
    while oracle.used < B:
        if strat == "epsilon_greedy" and rng.random() < eps:
            cand = [i for i in range(n) if pulls[i] == min(pulls)]
            i = rng.choice(cand) if cand else rng.randrange(n)
        elif strat == "successive_halving":
            # pick among top half by mean
            ranked = sorted(range(n), key=lambda x: (wins[x]/pulls[x] if pulls[x] else prior), reverse=True)
            alive = ranked[:max(1, len(ranked)//2)]
            i = rng.choice(alive)
        elif strat == "thompson":
            samples = []
            for i2 in range(n):
                a = 1 + wins[i2]; b = 1 + pulls[i2] - wins[i2]
                # beta sample via gamma approx using random.gammavariate
                x = rng.gammavariate(max(0.01,a), 1.0); y = rng.gammavariate(max(0.01,b), 1.0)
                samples.append(x/(x+y))
            i = max(range(n), key=lambda z: samples[z])
        else:  # ucb or default
            i = max(range(n), key=score)
        o = oracle.pull(i); pulls[i]+=1; wins[i]+=o
    # pick best empirical mean (break ties by pulls)
    best = max(range(n), key=lambda i: (wins[i]/pulls[i] if pulls[i] else -1, pulls[i]))
    return best

def _run_program_mechanism(code: str, task: Task, oracle: Oracle, rng: random.Random) -> int:
    """Execute a synthesized mechanism program in a restricted namespace."""
    ns = {"math": math, "range": range, "len": len, "max": max, "min": min, "sum": sum, "sorted": sorted, "list": list, "enumerate": enumerate}
    loc: Dict[str, Any] = {}
    try:
        exec(compile(code, "<invented_mechanism>", "exec"), ns, loc)  # noqa: S102 - sandboxed by AST check before call
        fn = loc.get("choose_arm")
        if not callable(fn):
            return rng.randrange(task.n)
        return int(fn(n_arms=task.n, budget=task.budget, pull=oracle.pull, rng=rng))
    except Exception:
        return rng.randrange(task.n)

def evaluate_mechanism(mechanism: Dict[str, Any], tasks: List[Task], seeds: List[int]) -> Dict[str, Any]:
    rows = []
    for t in tasks:
        for s in seeds:
            rows.append(solve_task(t, mechanism, s))
    mean_q = sum(r["quality"] for r in rows) / len(rows)
    mean_norm = sum(r["normalized"] for r in rows) / len(rows)
    mean_regret = sum(r["regret"] for r in rows) / len(rows)
    by_domain = {}
    for d in DOMAINS:
        dr = [r for r in rows if r["domain"] == d]
        by_domain[d] = sum(r["quality"] for r in dr) / len(dr) if dr else 0.0
    return {"mechanism_id": mechanism.get("id"), "mean_quality": mean_q, "mean_normalized": mean_norm,
            "mean_regret": mean_regret, "by_domain": by_domain, "n_evals": len(rows),
            "oracle_calls": sum(r["used"] for r in rows)}

def evaluate_policy(policy: Dict[str, Any], salt: str, dev_per_domain: int = 4, seeds: List[int] = None) -> Dict[str, Any]:
    """Evaluate an improver policy by how good a mechanism it discovers on a dev suite.
    This is the metric for second-order improvement."""
    from improver.candidate_generation.generator import generate_candidates
    from improver.adaptive_selection.selector import AdaptiveSelector
    from improver.invention_engine.invent import invent_mechanisms
    if seeds is None:
        seeds = [0, 1]
    dev_tasks = make_task_suite(salt, "dev", dev_per_domain, budget=policy.get("eval_budget", 16))
    sel_seeds = seeds[:1]
    # start from baseline mechanism
    incumbent = {"id": "baseline", "strategy": "epsilon_greedy", "epsilon": 0.3, "ucb_c": 1.0, "prior": 0.5, "warmup": 1, "kind": "param"}
    inc_score = evaluate_mechanism(incumbent, dev_tasks, sel_seeds)["mean_quality"]
    selector = AdaptiveSelector(policy)
    rng = _rng("policy", salt, policy.get("id",""))
    budget = int(policy.get("discovery_budget", 24))  # number of candidate evaluations
    inventions = int(policy.get("invention_quota", 4))
    best = incumbent; best_score = inc_score; history = []
    # generate invented candidates
    invented = invent_mechanisms(rng, inventions, salt=salt)
    # interleave generation and evaluation so adaptive selector can influence later candidates
    remaining = budget - len(invented)
    pool_fixed = list(invented)  # inventions first (fixed)
    evals = 0
    def _eval_cand(cand):
        nonlocal evals, best, best_score
        if evals >= budget: return
        sc = evaluate_mechanism(cand, dev_tasks, sel_seeds)["mean_quality"]
        evals += 1
        accepted = sc > best_score + float(policy.get("accept_margin", 0.0))
        selector.observe(cand.get("origin","unknown"), sc - best_score)
        history.append({"cand": cand.get("id"), "origin": cand.get("origin"), "score": sc, "delta": sc-best_score, "accepted": accepted})
        if accepted:
            best, best_score = cand, sc
    for cand in pool_fixed:
        _eval_cand(cand)
    # generate adaptively in small batches
    batch = max(2, remaining // 4) if remaining > 0 else 0
    produced = 0
    while produced < remaining and evals < budget:
        n = min(batch, remaining - produced)
        cands = generate_candidates(best, rng, n=n, policy=policy, adaptive=selector)
        for cand in cands:
            _eval_cand(cand)
        produced += n
    return {"policy_id": policy.get("id"), "baseline": inc_score, "best_score": best_score,
            "improvement": best_score - inc_score, "evals": evals, "accepted": sum(1 for h in history if h["accepted"]),
            "best_mechanism": best, "history": history, "selector_stats": selector.stats()}


def evaluate_policy_validated(policy: Dict[str, Any], salt: str, dev_per_domain: int = 4, seeds: List[int] = None,
                              holdout_per_domain: int = 4, holdout_seeds: List[int] = None) -> Dict[str, Any]:
    """Second-order metric with disjoint holdout (M1 / Stage 20.36).

    Discovery/selection happens on dev suite + selection seeds (same as evaluate_policy).
    Reported validated_yield is measured on a DISJOINT holdout suite and holdout seeds.
    This separates search from evaluation to reduce in-sample optimism/noise.

    Returns both in-sample improvement and validated_yield; validated_yield is the
    primary metric for confirmatory claims (see RSIX_SECOND_ORDER_POWER_AUDIT.md).
    """
    if seeds is None:
        seeds = [0, 1]
    if holdout_seeds is None:
        holdout_seeds = [101, 102, 103, 104, 105]
    # discovery (in-sample) - uses same mechanism as evaluate_policy
    dev_result = evaluate_policy(policy, salt, dev_per_domain=dev_per_domain, seeds=seeds)
    best = dev_result["best_mechanism"]
    incumbent = {"id": "baseline", "strategy": "epsilon_greedy", "epsilon": 0.3, "ucb_c": 1.0, "prior": 0.5, "warmup": 1, "kind": "param"}
    holdout_tasks = make_task_suite(salt, "holdout_valid", holdout_per_domain, budget=policy.get("eval_budget", 16))
    incumbent_hold = evaluate_mechanism(incumbent, holdout_tasks, holdout_seeds)["mean_quality"]
    best_hold = evaluate_mechanism(best, holdout_tasks, holdout_seeds)["mean_quality"]
    return {
        "policy_id": policy.get("id"),
        "in_sample_improvement": dev_result["improvement"],
        "in_sample_baseline": dev_result["baseline"],
        "in_sample_best_score": dev_result["best_score"],
        "validated_baseline": incumbent_hold,
        "validated_best_score": best_hold,
        "validated_yield": best_hold - incumbent_hold,
        "dev_suite": "dev",
        "holdout_suite": "holdout_valid",
        "selection_seeds": list(seeds),
        "holdout_seeds": list(holdout_seeds),
        "discovery_budget": int(policy.get("discovery_budget", 24)),
        "evals": dev_result["evals"],
        "best_mechanism": best,
        "selector_stats": dev_result.get("selector_stats"),
        "metric_note": "validated_yield is primary for confirmatory claims; in_sample_improvement is diagnostic only",
    }
