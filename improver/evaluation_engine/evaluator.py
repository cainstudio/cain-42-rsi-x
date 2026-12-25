"""Deterministic evaluation engine (stdlib-only).

Tasks: budgeted best-arm identification over noisy candidates (3 domains differ in noise/structure).
A mechanism is a dict describing a search strategy; the solver uses it to pick a candidate under a fixed oracle-call budget.
Score = mean normalized quality over tasks. All randomness is seeded.
"""
from __future__ import annotations
import hashlib, json, math, os, random, shutil, uuid
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional, Tuple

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

    def real(self, arm: int) -> int:
        """The hidden arm behind the number that a mechanism uses."""
        return arm


PAIRED = "paired.v1"


class PairedOracle(Oracle):
    """Common random numbers for comparing mechanisms on one task.

    The k-th pull of a hidden arm gives the same reward to every mechanism, and the j-th arm that a mechanism touches
    is the same hidden arm for every mechanism. Each mechanism still sees a uniformly shuffled task with independent
    rewards, so its expected score is unchanged; only the noise of a difference shrinks. Arms are renamed as they are
    touched, so a program cannot choose which hidden arm comes next.
    """
    def __init__(self, task: Task, seed: int):
        super().__init__(task, None)
        self.seed, self.names, self.pulls = seed, {}, {}
        self.order = list(range(task.n))
        _rng(PAIRED, "order", task.uid, seed).shuffle(self.order)

    def real(self, arm: int) -> int:
        return self.order[self.names.setdefault(arm, len(self.names))]

    def pull(self, arm: int) -> float:
        hidden = self.real(arm)
        self.pulls[hidden] = self.pulls.get(hidden, 0) + 1
        self.rng = _rng(PAIRED, "reward", self.task.uid, self.seed, hidden, self.pulls[hidden])
        return super().pull(hidden)


def make_oracle(task: Task, seed: int, mechanism_id: str, pairing: Optional[str] = None):
    """(oracle, the mechanism's own random stream)."""
    if pairing is None:  # Stage 20.31 and earlier: one stream per mechanism id
        rng = _rng("eval", task.uid, seed, mechanism_id)
        return Oracle(task, rng), rng
    if pairing != PAIRED:
        raise ValueError(f"unknown_pairing:{pairing}")
    return PairedOracle(task, seed), _rng(PAIRED, "solver", task.uid, seed)


def _validate_mechanism(mechanism: Dict[str, Any]) -> None:
    if not isinstance(mechanism, dict):
        raise TypeError("mechanism_must_be_dict")
    kind = mechanism.get("kind", "param")
    if kind not in ("param", "program"):
        raise ValueError(f"bad_kind:{kind}")
    if kind == "program":
        code = mechanism.get("code")
        if not isinstance(code, str) or not code.strip():
            raise ValueError("program_missing_code")
        if len(code) > 20000:
            raise ValueError("program_too_large")
    strat = mechanism.get("strategy", "epsilon_greedy")
    if strat not in ("epsilon_greedy", "ucb", "thompson", "successive_halving"):
        # param mechanisms may carry unknown strategy; force safe default at runtime
        mechanism["strategy"] = "epsilon_greedy"


def solve_task(task: Task, mechanism: Dict[str, Any], seed: int, pairing: Optional[str] = None) -> Dict[str, Any]:
    """Run a parameter mechanism on one task. Programs are refused: they need evaluate_mechanism and an approval."""
    if isinstance(mechanism, dict) and mechanism.get("kind") == "program":
        raise PermissionError("program_requires_authorized_evaluation")
    if type(task).__name__ == "SearchTask":  # the exam unit of the engine `meta`: a whole search with this search policy
        from improver.meta_improver.yields import yield_of
        found = yield_of(mechanism, task)
        return {"uid": task.uid, "domain": task.domain, "choice": None, "quality": found, "best": 1.0, "regret": 1.0 - found,
                "used": 1, "budget": 1, "normalized": found}
    if hasattr(task, "optimum"):  # Stage 20.33 families; a solver that is not a valid list of weights is refused, not replaced
        from improver.adaptive_improver.families import play
        share = play(task, mechanism)
        return {"uid": task.uid, "domain": task.domain, "choice": None, "quality": share, "best": 1.0, "regret": 1.0 - share,
                "used": 1, "budget": 1, "normalized": share}
    try:
        _validate_mechanism(mechanism)
    except Exception:
        mechanism = {"id": "invalid", "kind": "param", "strategy": "epsilon_greedy", "epsilon": 0.3, "ucb_c": 1.0, "prior": 0.5, "warmup": 1}
    oracle, rng = make_oracle(task, seed, mechanism.get("id", ""), pairing)
    n, B = task.n, task.budget
    choice = _run_param_mechanism(mechanism, task, oracle, rng)
    if not isinstance(choice, int) or not (0 <= choice < n):
        choice = 0
    choice = oracle.real(choice)
    q = task.qualities[choice]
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

def _run_program(mechanism: Dict[str, Any], tasks: List[Task], seeds: List[int], generation: Any,
                 parent_generation: Any, still_open, pairing: Optional[str] = None) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], str]:
    """Run an approved program in the isolated worker, 32 tasks at a time. Any problem gives marked failure rows."""
    from improver.invention_engine.isolation import IsolationError, LEVEL
    from improver.invention_engine.launch import execute
    label = lambda g: None if g is None else f"G{g}"
    rows, attested, failure = [], [], None
    for seed in seeds:
        for start in range(0, len(tasks), 32):
            batch = tasks[start:start + 32]
            try:
                if os.environ.get("RSIX_REQUIRED_ISOLATION", LEVEL) != LEVEL:
                    raise IsolationError("isolation_downgrade_refused")
                if not shutil.which("bwrap"):
                    raise IsolationError("bubblewrap_unavailable")
                result, receipt = execute(
                    {"code": mechanism["code"], "mechanism_id": str(mechanism.get("id", "")), "seed": int(seed),
                     "timeout_s": 2.0, "tasks": [asdict(t) for t in batch], "generation": label(generation),
                     "parent_generation": label(parent_generation), **({"pairing": pairing} if pairing else {})},
                    required=LEVEL, authorize=lambda request_sha256: still_open())  # asked again before every worker
                rows.extend(result); attested.append({"receipt": receipt, "rows": result})
            except (IsolationError, ValueError) as exc:
                failure = "candidate_failed_in_worker" if str(exc) == "worker_rejected" else f"isolation_gate:{exc}"
                rows.extend(_program_failure_row(t, mechanism, seed, failure) for t in batch)
    return rows, attested, failure


def _program_failure_row(task: Task, mechanism: Dict[str, Any], seed: int, reason: str) -> Dict[str, Any]:
    # Fail closed: deterministic fallback score, marked as failure.
    q = task.qualities[0] if task.qualities else 0.0
    best = max(task.qualities) if task.qualities else 0.0
    return {"uid": task.uid, "domain": task.domain, "choice": 0, "quality": q,
            "best": best, "regret": best - q, "used": 0, "budget": task.budget,
            "normalized": q / best if best > 0 else 0.0,
            "error": reason, "mechanism_id": mechanism.get("id")}


def _task_spec_for_auth(tasks: List[Task], seeds: List[int], purpose: str = "development",
                        pairing: Optional[str] = None) -> Dict[str, Any]:
    from improver.evaluation_engine.security_profile import sha256_obj
    return {
        **({"pairing": pairing} if pairing else {}),  # absent in receipts of independent runs, as before
        "n_tasks": len(tasks),
        "seeds": list(seeds),
        "task_uids_sha256": sha256_obj([t.uid for t in tasks]),
        "purpose": purpose,
        "task_contents_sha256": sha256_obj([asdict(t) for t in tasks]),
        "task_domains": sorted(set(t.domain for t in tasks)),
    }


REPO = "cainstudio/cain-42-rsi-x"


def current_commit(given: str = "") -> str:
    """The commit written into approvals and receipts. In production it must be the real one."""
    from improver.evaluation_engine.security_profile import _git_commit
    from improver.governance.authorization import production_requested
    label = given or os.environ.get("RSIX_COMMIT", "")
    if label and not production_requested():
        return label
    actual = _git_commit()
    if not actual or (label and label != actual):
        raise PermissionError("commit_unknown_or_wrong")
    return actual


def execution_scope(mechanism, tasks, seeds, *, purpose="development", pairing=None, generation, parent_generation, policy, commit) -> Dict[str, Any]:
    from improver.evaluation_engine.security_profile import sha256_bytes, sha256_obj
    return {"candidate_id": str(mechanism.get("id")), "candidate_code_sha256": sha256_bytes((mechanism.get("code") or "").encode()),
            "task_spec_sha256": sha256_obj(_task_spec_for_auth(tasks, seeds, purpose, pairing)), "policy_sha256": sha256_obj(policy or {}),
            "repo": os.environ.get("RSIX_REPO", REPO), "commit": commit, "generation": generation,
            "parent_generation": parent_generation}


def _local_dev_governance():
    from improver.governance.authorization import AuthorizationLedger, LocalDevApprover, production_requested
    if production_requested():
        raise PermissionError("production_mode_rejects_local_dev_autoauth")
    return LocalDevApprover(AuthorizationLedger(os.environ.get("RSIX_LOCAL_AUTH_LEDGER") or ".rsix_local_auth.sqlite3"))


def evaluate_mechanism(mechanism: Dict[str, Any], tasks: List[Task], seeds: List[int],
                       *, generation: Any = None, parent_generation: Any = None,
                       policy: Optional[Dict[str, Any]] = None, evaluator_commit: str = "",
                       authorization: Optional[Dict[str, Any]] = None, auth_ledger: Any = None,
                       governance: Any = None, purpose: str = "development",
                       pairing: Optional[str] = None) -> Dict[str, Any]:
    """Score a mechanism. NO AUTHORIZATION -> NO EXECUTION: a program needs `governance` (an approver) or a
    registered `authorization` with its `auth_ledger`. There is no setting that turns this off."""
    from improver.evaluation_engine.security_profile import make_receipt
    from improver.governance.authorization import AuthorizationLedger, EXECUTE
    mechanism = dict(mechanism)
    is_program = mechanism.get("kind") == "program"  # any other kind only ever runs our own parameter solver
    if pairing not in (None, PAIRED):
        raise ValueError(f"unknown_pairing:{pairing}")
    policy = policy or {}
    rows: List[Dict[str, Any]] = []
    attested, gate_failure, link, ledger, commit = [], None, None, None, evaluator_commit
    if is_program:
        fail = lambda reason: [_program_failure_row(t, mechanism, s, reason) for s in seeds for t in tasks]
        try:
            if governance is None and authorization is None and os.environ.get("RSIX_LOCAL_DEV_AUTOAUTH") == "1":
                governance = _local_dev_governance()
            commit = current_commit(evaluator_commit)
            scope = execution_scope(mechanism, tasks, seeds, purpose=purpose, pairing=pairing, generation=generation, parent_generation=parent_generation,
                                    policy=policy, commit=commit)
            from improver.invention_engine.sandbox import validate_program
            valid, reason = validate_program(mechanism.get("code", ""))  # syntax only, nothing runs
            if not valid:
                gate_failure = f"prevalidate:{reason}"
            else:
                if governance is not None:
                    ledger, authorization = governance.ledger, governance.approve(EXECUTE, scope)
                elif authorization is None or auth_ledger is None:
                    raise PermissionError("missing_execution_authorization")
                else:
                    ledger = auth_ledger if isinstance(auth_ledger, AuthorizationLedger) else AuthorizationLedger(auth_ledger)
                execution_id = "exec-" + uuid.uuid4().hex
                started = ledger.begin_execution(authorization, execution_id=execution_id, **scope)
                link = {"execution_id": execution_id, "authorization_id": started["authorization_id"]}
        except (PermissionError, ValueError) as e:  # AuthorizationError is a ValueError
            gate_failure = f"authorization_denied:{type(e).__name__}:{e}"
        if link:
            rows, attested, gate_failure = _run_program(
                mechanism, tasks, seeds, generation, parent_generation, lambda: ledger.execution_open(link["execution_id"]), pairing)
        else:
            rows = fail(gate_failure)
    else:
        try:
            commit = current_commit(evaluator_commit)
        except PermissionError:
            commit = evaluator_commit  # no git: the receipt says so and cannot support an adoption
        rows = [solve_task(t, mechanism, s, pairing) for t in tasks for s in seeds]
    mean_q = sum(r["quality"] for r in rows) / len(rows)
    mean_norm = sum(r["normalized"] for r in rows) / len(rows)
    mean_regret = sum(r["regret"] for r in rows) / len(rows)
    by_domain = {}
    new = sorted({r["domain"] for r in rows} - set(DOMAINS))     # the newer families were reported as 0 for the three oldest ones
    for d in new or DOMAINS:
        dr = [r for r in rows if r["domain"] == d]
        by_domain[d] = sum(r["quality"] for r in dr) / len(dr) if dr else 0.0
    failures = [r for r in rows if r.get("error")]
    oracle_calls = sum(r["used"] for r in rows)
    result = {"mechanism_id": mechanism.get("id"), "mean_quality": mean_q, "mean_normalized": mean_norm,
            "mean_regret": mean_regret, "by_domain": by_domain, "n_evals": len(rows),
            "oracle_calls": oracle_calls,
            "n_failures": len(failures), "failure_reasons": sorted(set(r.get("error") for r in failures))[:10]}
    if is_program:
        isolated = bool(attested) and gate_failure is None
        required, actual = "OS_ISOLATED_UNPRIVILEGED_SECCOMP", "RESTRICTED_SUBPROCESS"
        if isolated:
            actual = required
        controls = {"bwrap_required": True, "bwrap_used": bool(attested), "seccomp_required": True,
                    "gate_failure": gate_failure,
                    "attested_runs": [{"receipt_id": a["receipt"]["receipt_id"], "receipt_hash": a["receipt"]["receipt_hash"]}
                                      for a in attested]}
    else:
        required = actual = "VALIDATION_ONLY"  # no untrusted code runs, so no sandbox is needed
        controls = {"bwrap_required": False, "bwrap_used": False, "seccomp_required": False}
    execution = {"n_evals": len(rows), "n_failures": len(failures), "oracle_calls": oracle_calls}
    if link:
        execution.update(authorization=link, attested_runs=attested)
    receipt = make_receipt(
        candidate=mechanism, task_spec=_task_spec_for_auth(tasks, seeds, purpose, pairing), generation=generation,
        parent_generation=parent_generation, evaluator_commit=commit, worker_commit=commit, policy=policy,
        required_profile=required, actual_profile=actual, controls=controls, execution=execution,
        result={"mean_quality": mean_q, "mean_normalized": mean_norm, "mean_regret": mean_regret,
                "oracle_calls": oracle_calls,
                "rows": [{"uid": r["uid"], "domain": r["domain"], "quality": r["quality"], **({"failed": True} if r.get("error") else {})}
                         for r in rows]},
        rejection_reason=failures[0]["error"] if failures else None)
    if link:
        ledger.finish_execution(link["execution_id"], receipt)
    result["execution_receipt"] = receipt
    return result


def require_authorized(result: Dict[str, Any]) -> Dict[str, Any]:
    """A refused program is not a bad program: stop instead of scoring it as a failure."""
    denied = [r for r in result["failure_reasons"] if str(r).startswith(("authorization_denied", "isolation_gate"))]
    if denied:
        raise PermissionError(denied[0])
    return result

def evaluate_policy(policy: Dict[str, Any], salt: str, dev_per_domain: int = 4, seeds: List[int] = None, use_all_seeds: bool = False,
                    *, governance: Any = None, generation: Any = None, parent_generation: Any = None) -> Dict[str, Any]:
    """Evaluate an improver policy by how good a mechanism it discovers on a dev suite.
    This is the metric for second-order improvement.

    use_all_seeds=False (default) preserves legacy behavior (seeds[:1]) for
    reproducibility of prior campaigns. Campaign 3+ should pass use_all_seeds=True
    to reduce selection noise (a diagnosed bottleneck in campaign 2).
    """
    from improver.candidate_generation.generator import generate_candidates
    from improver.adaptive_selection.selector import AdaptiveSelector
    from improver.invention_engine.invent import invent_mechanisms
    if seeds is None:
        seeds = [0, 1]
    dev_tasks = make_task_suite(salt, "dev", dev_per_domain, budget=policy.get("eval_budget", 16))
    sel_seeds = list(seeds) if use_all_seeds else seeds[:1]
    program_receipts = []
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
        evaluation = require_authorized(evaluate_mechanism(cand, dev_tasks, sel_seeds, governance=governance, policy=policy,
                                                           generation=generation, parent_generation=parent_generation))
        sc = evaluation["mean_quality"]
        if cand.get("kind") == "program":
            program_receipts.append(evaluation["execution_receipt"]["receipt_hash"])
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
            "best_mechanism": best, "history": history, "selector_stats": selector.stats(), "program_receipts": program_receipts}
