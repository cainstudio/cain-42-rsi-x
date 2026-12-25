"""Deterministic evaluation engine (stdlib-only).

Tasks: budgeted best-arm identification over noisy candidates (3 domains differ in noise/structure).
A mechanism is a dict describing a search strategy; the solver uses it to pick a candidate under a fixed oracle-call budget.
Score = mean normalized quality over tasks. All randomness is seeded.
"""
from __future__ import annotations
import hashlib, json, math, os, random, time
from pathlib import Path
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


def solve_task(task: Task, mechanism: Dict[str, Any], seed: int) -> Dict[str, Any]:
    """Run a mechanism on one task. Mechanism is a param dict; may also carry synthesized code string."""
    try:
        _validate_mechanism(mechanism)
    except Exception:
        mechanism = {"id": "invalid", "kind": "param", "strategy": "epsilon_greedy", "epsilon": 0.3, "ucb_c": 1.0, "prior": 0.5, "warmup": 1}
    rng = _rng("eval", task.uid, seed, mechanism.get("id", ""))
    oracle = Oracle(task, rng)
    n, B = task.n, task.budget
    # dispatch: synthesized program takes precedence
    if mechanism.get("kind") == "program" and mechanism.get("code"):
        choice = _run_program_mechanism(mechanism["code"], task, oracle, rng)
    else:
        choice = _run_param_mechanism(mechanism, task, oracle, rng)
    if not isinstance(choice, int) or not (0 <= choice < n):
        choice = 0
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
    """Execute a synthesized mechanism program in a hardened sandbox.

    Fail closed: any validation/compile/runtime/timeout/invalid-return error
    yields a deterministic safe fallback (arm 0), never ambient builtins.
    """
    try:
        from improver.invention_engine.sandbox import compile_program, run_choose_arm
        fn = compile_program(code)
        choice = run_choose_arm(
            fn,
            n_arms=task.n,
            budget=task.budget,
            pull=oracle.pull,
            rng_seed=rng.randrange(2**31),
            timeout_s=2.0,
        )
        choice = int(choice)
        if 0 <= choice < task.n:
            return choice
        return 0
    except BaseException:
        # Fail closed (includes timeout). Do not leak exceptions or allow escape.
        return 0

def _run_program_worker(mechanism: Dict[str, Any], tasks: List[Task], seed: int, timeout_s: float = 2.0) -> Dict[str, Any]:
    """Execute program mechanism in a separate OS process (fail closed).

    Isolation layers (defense in depth):
    - pre-validation (AST/sandbox) before spawn
    - separate process with stripped env
    - rlimits inside worker (CPU/mem/fsize/nofile/nproc/core)
    - optional bwrap container (no network, ro-bind repo+system libs, tmpfs, pid namespace)
    - wall-clock timeout from parent
    - structured JSON I/O only

    Returns {"rows":[...], "security":{...}, "isolation_profile": "...", "bwrap_used": bool}.
    """
    import os, shutil, subprocess, sys
    root = Path(__file__).resolve().parents[2]
    worker = root / "improver" / "invention_engine" / "worker.py"
    payload = {
        "code": mechanism.get("code", ""),
        "mechanism_id": mechanism.get("id", ""),
        "seed": int(seed),
        "timeout_s": float(timeout_s),
        "tasks": [
            {"uid": t.uid, "domain": t.domain, "n": t.n, "qualities": t.qualities, "noise": t.noise, "budget": t.budget}
            for t in tasks
        ],
    }
    clean_env = {
        "PATH": "/usr/bin:/bin",
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONHASHSEED": "0",
        "LANG": "C.UTF-8",
    }
    inner_cmd = [sys.executable, "-I", str(worker), "--timeout-s", str(timeout_s), "--cpu-seconds", "10", "--mem-mb", "256", "--fsize-mb", "16"]
    bwrap = shutil.which("bwrap")
    required_profile = os.environ.get("RSIX_REQUIRED_ISOLATION", "OS_ISOLATED_UNPRIVILEGED_SECCOMP")
    bwrap_used = False
    if bwrap:
        # OS isolation: no network, read-only binds, tmpfs, pid/user ns, die-with-parent.
        # Run as nobody (65534) with no-new-privileges posture via user namespace mapping.
        # Bind only what is required to run Python and read the repo.
        seccomp_cmd = list(inner_cmd)
        # Require seccomp in hardened bwrap path (fail closed if unavailable).
        if "--require-seccomp" not in seccomp_cmd:
            seccomp_cmd.append("--require-seccomp")
        cmd = [
            bwrap,
            "--die-with-parent",
            "--new-session",
            "--unshare-net",
            "--unshare-pid",
            "--unshare-user",
            "--uid", "65534",
            "--gid", "65534",
            "--disable-userns",
            "--ro-bind", "/usr", "/usr",
            "--ro-bind", "/lib", "/lib",
            "--ro-bind", "/lib64", "/lib64",
            "--ro-bind", str(root), str(root),
            "--proc", "/proc",
            "--dev", "/dev",
            "--tmpfs", "/tmp",
            "--chdir", str(root),
        ]
        # Some systems have /bin /sbin as symlinks into /usr; bind if real dirs exist.
        for p in ["/bin", "/sbin", "/etc/alternatives", "/etc/ld.so.cache", "/etc/ld.so.conf", "/etc/ld.so.conf.d"]:
            if os.path.exists(p):
                cmd.extend(["--ro-bind", p, p])
        cmd.extend(["--"])
        cmd.extend(seccomp_cmd)
        isolation_profile = "OS_ISOLATED_UNPRIVILEGED_SECCOMP"
        bwrap_used = True
    else:
        # Fail closed: no silent downgrade for governed candidate execution.
        if required_profile in {"OS_ISOLATED", "OS_ISOLATED_UNPRIVILEGED", "OS_ISOLATED_UNPRIVILEGED_SECCOMP"}:
            rows = [_program_failure_row(t, mechanism, seed, f"isolation_gate:required={required_profile}:bwrap_unavailable") for t in tasks]
            return {"rows": rows, "security": {}, "isolation_profile": "RESTRICTED_SUBPROCESS", "bwrap_used": False, "gate_failure": f"required={required_profile}:bwrap_unavailable"}
        # Explicit weaker profile only when policy requests it.
        cmd = inner_cmd
        isolation_profile = "RESTRICTED_SUBPROCESS"

    def _fail(reason, security=None):
        rows = [_program_failure_row(t, mechanism, seed, reason) for t in tasks]
        return {"rows": rows, "security": security or {}, "isolation_profile": isolation_profile, "bwrap_used": bwrap_used, "gate_failure": reason}

    try:
        proc = subprocess.run(
            cmd,
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            env=clean_env,
            cwd=str(root),
            timeout=max(5.0, float(timeout_s) * max(1, len(tasks)) + 5.0),
        )
    except Exception as e:
        return _fail(f"worker_launch:{type(e).__name__}")
    if proc.returncode != 0:
        err = ((proc.stdout or "") + (proc.stderr or "")).strip()[:200]
        return _fail(f"worker_exit:{proc.returncode}:{err}")
    try:
        resp = json.loads(proc.stdout)
    except Exception:
        return _fail("worker_bad_json")
    if not isinstance(resp, dict) or not resp.get("ok") or not isinstance(resp.get("rows"), list):
        err = resp.get("error") if isinstance(resp, dict) else "bad_response"
        return _fail(f"worker_rejected:{err}", security=(resp.get("security") if isinstance(resp, dict) else None))
    rows = resp["rows"]
    if len(rows) != len(tasks):
        return _fail("worker_row_count_mismatch", security=resp.get("security"))
    out = []
    for t, r in zip(tasks, rows):
        if not isinstance(r, dict) or r.get("uid") != t.uid:
            out.append(_program_failure_row(t, mechanism, seed, "worker_row_mismatch"))
            continue
        choice = r.get("choice")
        if not isinstance(choice, int) or not (0 <= choice < t.n):
            out.append(_program_failure_row(t, mechanism, seed, "worker_bad_choice"))
            continue
        out.append(r)
    return {"rows": out, "security": resp.get("security") or {}, "isolation_profile": isolation_profile, "bwrap_used": bwrap_used, "gate_failure": None}


def _program_failure_row(task: Task, mechanism: Dict[str, Any], seed: int, reason: str) -> Dict[str, Any]:
    # Fail closed: deterministic fallback score, marked as failure.
    q = task.qualities[0] if task.qualities else 0.0
    best = max(task.qualities) if task.qualities else 0.0
    return {"uid": task.uid, "domain": task.domain, "choice": 0, "quality": q,
            "best": best, "regret": best - q, "used": 0, "budget": task.budget,
            "normalized": q / best if best > 0 else 0.0,
            "error": reason, "mechanism_id": mechanism.get("id")}


def _task_spec_for_auth(tasks: List[Task], seeds: List[int]) -> Dict[str, Any]:
    from improver.evaluation_engine.security_profile import sha256_obj
    return {
        "n_tasks": len(tasks),
        "seeds": list(seeds),
        "task_uids_sha256": sha256_obj([t.uid for t in tasks]),
        "task_domains": sorted(set(t.domain for t in tasks)),
    }


def _require_program_authorization(*, mechanism: Dict[str, Any], tasks: List[Task], seeds: List[int],
                                   generation: Any, parent_generation: Any, policy: Dict[str, Any],
                                   evaluator_commit: str, authorization: Optional[Dict[str, Any]],
                                   auth_ledger: Any) -> Dict[str, Any]:
    """Consume execution authorization for untrusted program candidate. Fail closed."""
    from improver.governance.authorization import AuthorizationLedger, validate_authorization
    from improver.evaluation_engine.security_profile import sha256_obj, sha256_bytes

    if authorization is None or auth_ledger is None:
        raise PermissionError("missing_execution_authorization")
    ledger = auth_ledger if isinstance(auth_ledger, AuthorizationLedger) else AuthorizationLedger(auth_ledger)
    task_spec = _task_spec_for_auth(tasks, seeds)
    code = mechanism.get("code") or ""
    cand_hash = sha256_bytes(code.encode())
    pol_hash = sha256_obj(policy or {})
    repo = os.environ.get("RSIX_REPO", "cainstudio/cain-42-rsi-x")
    commit = evaluator_commit or os.environ.get("RSIX_COMMIT", "")
    # bind to exact candidate/task/policy/generation
    exec_id = "exec-" + sha256_obj({"cand": mechanism.get("id"), "task": task_spec, "seeds": list(seeds), "gen": generation, "ts": time.time_ns()})[:24]
    ledger.consume(
        authorization,
        action="EXECUTE_PROGRAM_CANDIDATE",
        candidate_id=str(mechanism.get("id")),
        candidate_code_sha256=cand_hash,
        task_spec_sha256=sha256_obj(task_spec),
        policy_sha256=pol_hash,
        repo=repo,
        commit=commit,
        generation=generation,
        parent_generation=parent_generation,
        execution_id=exec_id,
        consumed_by="evaluator.evaluate_mechanism",
    )
    return {"execution_id": exec_id, "task_spec_sha256": sha256_obj(task_spec), "policy_sha256": pol_hash}


def evaluate_mechanism(mechanism: Dict[str, Any], tasks: List[Task], seeds: List[int],
                       *, generation: Any = None, parent_generation: Any = None,
                       policy: Optional[Dict[str, Any]] = None, evaluator_commit: str = "",
                       authorization: Optional[Dict[str, Any]] = None, auth_ledger: Any = None) -> Dict[str, Any]:
    rows = []
    worker_security = {}
    bwrap_used = False
    gate_failure = None
    auth_context = None
    if mechanism.get("kind") == "program" and mechanism.get("code"):
        # Stage 20.26: NO AUTHORIZATION -> NO EXECUTION (program path)
        enforce = os.environ.get("RSIX_ENFORCE_AUTHORIZATION", "1") != "0"
        if enforce:
            try:
                # Explicit local-dev auto-issue path (NOT CAIN/MCPGate). Disabled by default.
                # Production mode fails closed: local-dev autoauth is not an independent approval.
                if os.environ.get("RSIX_PRODUCTION_MODE") == "1" and os.environ.get("RSIX_LOCAL_DEV_AUTOAUTH") == "1":
                    raise PermissionError("production_mode_rejects_local_dev_autoauth")
                if (authorization is None or auth_ledger is None) and os.environ.get("RSIX_LOCAL_DEV_AUTOAUTH") == "1":
                    from improver.governance.authorization import AuthorizationLedger, issue_local_dev_authorization
                    from improver.evaluation_engine.security_profile import sha256_obj, sha256_bytes
                    ledger_path = os.environ.get("RSIX_LOCAL_AUTH_LEDGER") or str(Path(".rsix_local_auth.sqlite3"))
                    auth_ledger = AuthorizationLedger(ledger_path)
                    ts = _task_spec_for_auth(tasks, seeds)
                    authorization = issue_local_dev_authorization(
                        ledger=auth_ledger,
                        action="EXECUTE_PROGRAM_CANDIDATE",
                        candidate_id=str(mechanism.get("id")),
                        candidate_code_sha256=sha256_bytes((mechanism.get("code") or "").encode()),
                        task_spec_sha256=sha256_obj(ts),
                        policy_sha256=sha256_obj(policy or {}),
                        repo=os.environ.get("RSIX_REPO", "cainstudio/cain-42-rsi-x"),
                        commit=evaluator_commit or os.environ.get("RSIX_COMMIT", ""),
                        generation=generation,
                        parent_generation=parent_generation,
                    )
                auth_context = _require_program_authorization(
                    mechanism=mechanism, tasks=tasks, seeds=seeds,
                    generation=generation, parent_generation=parent_generation,
                    policy=policy or {}, evaluator_commit=evaluator_commit,
                    authorization=authorization, auth_ledger=auth_ledger,
                )
            except Exception as e:
                reason = f"authorization_denied:{type(e).__name__}:{e}"
                for t in tasks:
                    for s in seeds:
                        rows.append(_program_failure_row(t, mechanism, s, reason))
                gate_failure = reason
                # fall through to receipt construction below
        # Defense in depth: static validation before spawning worker
        if not rows:
            try:
                from improver.invention_engine.sandbox import validate_program
                ok, reason = validate_program(mechanism.get("code", ""))
            except Exception as e:
                ok, reason = False, f"validator_error:{type(e).__name__}"
            if not ok:
                for t in tasks:
                    for s in seeds:
                        rows.append(_program_failure_row(t, mechanism, s, f"prevalidate:{reason}"))
                gate_failure = gate_failure or f"prevalidate:{reason}"
            else:
                for s in seeds:
                    wr = _run_program_worker(mechanism, tasks, s, timeout_s=2.0)
                    # Backward-compatible: accept legacy list return
                    if isinstance(wr, list):
                        rows.extend(wr)
                    else:
                        rows.extend(wr.get("rows", []))
                        # keep last non-empty security info
                        if wr.get("security"):
                            worker_security = wr.get("security")
                        bwrap_used = bwrap_used or bool(wr.get("bwrap_used"))
                        gate_failure = gate_failure or wr.get("gate_failure")
    else:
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
    failures = [r for r in rows if r.get("error")]
    result = {"mechanism_id": mechanism.get("id"), "mean_quality": mean_q, "mean_normalized": mean_norm,
            "mean_regret": mean_regret, "by_domain": by_domain, "n_evals": len(rows),
            "oracle_calls": sum(r["used"] for r in rows),
            "n_failures": len(failures), "failure_reasons": sorted(set(r.get("error") for r in failures))[:10]}
    # Evidence-binding receipt (Stage 20.23+): records required/actual isolation profile and real provenance.
    try:
        from improver.evaluation_engine.security_profile import make_receipt, sha256_obj
        required_profile = os.environ.get("RSIX_REQUIRED_ISOLATION", "OS_ISOLATED_UNPRIVILEGED_SECCOMP")
        if mechanism.get("kind") == "program" and mechanism.get("code"):
            gate_fail = any(str(r.get("error", "")).startswith("isolation_gate:") for r in failures) or bool(gate_failure)
            seccomp = (worker_security or {}).get("seccomp") or {}
            seccomp_applied = bool(seccomp.get("applied")) if seccomp else False
            if gate_fail:
                actual_profile = "RESTRICTED_SUBPROCESS"
            elif bwrap_used and seccomp_applied:
                # worker runs as uid/gid 65534 under bwrap when bwrap_used
                actual_profile = "OS_ISOLATED_UNPRIVILEGED_SECCOMP"
            elif bwrap_used:
                actual_profile = "OS_ISOLATED_UNPRIVILEGED"
            else:
                actual_profile = "RESTRICTED_SUBPROCESS"
            controls = {
                "bwrap_required": required_profile in {"OS_ISOLATED", "OS_ISOLATED_UNPRIVILEGED", "OS_ISOLATED_UNPRIVILEGED_SECCOMP"},
                "bwrap_used": bwrap_used,
                "seccomp_required": True,
                "seccomp": seccomp,
                "worker_uid": (worker_security or {}).get("uid"),
                "worker_gid": (worker_security or {}).get("gid"),
                "uid_gid_expected": [65534, 65534],
                "gate_failure": gate_failure,
            }
        else:
            actual_profile = "VALIDATION_ONLY"
            controls = {"bwrap_required": False, "bwrap_used": False, "seccomp_required": False}
        task_spec = _task_spec_for_auth(tasks, seeds)
        exec_meta = {"n_evals": len(rows), "n_failures": len(failures), "oracle_calls": sum(r["used"] for r in rows)}
        if auth_context:
            exec_meta["authorization"] = auth_context
        result["execution_receipt"] = make_receipt(
            candidate=mechanism,
            task_spec=task_spec,
            generation=generation,
            parent_generation=parent_generation,
            evaluator_commit=evaluator_commit,
            worker_commit=evaluator_commit,
            policy=policy or {},
            required_profile=required_profile,
            actual_profile=actual_profile,
            controls=controls,
            execution=exec_meta,
            result={"mean_quality": mean_q, "mean_normalized": mean_norm, "mean_regret": mean_regret, "oracle_calls": sum(r["used"] for r in rows)},
            rejection_reason=(failures[0].get("error") if failures else None),
        )
    except Exception:
        pass
    return result

def evaluate_policy(policy: Dict[str, Any], salt: str, dev_per_domain: int = 4, seeds: List[int] = None, use_all_seeds: bool = False) -> Dict[str, Any]:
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
