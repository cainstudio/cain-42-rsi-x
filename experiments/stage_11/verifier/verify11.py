#!/usr/bin/env python3
"""Independent verifier for a Stage 11 run. Does NOT import Stage 11 code (src/, run11.py).

  python3 -I verify11.py RUN_DIR [--repo REPO] [--allow-smoke]

Re-implemented here from the written spec (core11 docstrings / PREREGISTRATION.json):
  * the common-random-number oracle and the DSL interpreter,
  * hash-chain checks of every lineage checkpoint,
  * test scores of every DSL final incumbent and DSL fixed baseline on T_orig (exact match required),
  * arm means and the H1-H5 mean differences, H6 counts, equal-compute counters,
  * preregistration integrity: prereg hash recorded by the run == hash of PREREGISTRATION.json in the
    commit the run reports, run tree clean, and that commit is an ancestor of the repository HEAD,
  * that no lineage artifact mentions the untouched test salt.
Task generation itself comes from the legacy module improver.evaluation_engine.evaluator.make_task
(shared with the run; it is pre-Stage-11 code). Legacy mechanisms are not re-scored here (stated in output).
"""
import hashlib
import json
import math
import random
import subprocess
import sys
from pathlib import Path

run = Path(sys.argv[1]).resolve()
repo = Path(sys.argv[sys.argv.index("--repo") + 1]).resolve() if "--repo" in sys.argv else Path(__file__).resolve().parents[3]
sys.path.insert(0, str(repo))
from improver.evaluation_engine.evaluator import make_task  # noqa: E402  (legacy task generator)

R = json.loads((run / "RESULTS.json").read_text())
P = json.loads((run / "prereg_frozen.json").read_text())
checks = []


def check(name, ok, detail=""):
    checks.append({"check": name, "ok": bool(ok), "detail": detail})


def sid(*parts):
    return int.from_bytes(hashlib.sha256("|".join(map(str, parts)).encode()).digest()[:8], "big")


# ------------------------------------------------------------------ independent CRN oracle + interpreter
class Oracle:
    def __init__(self, task, seed):
        self.t, self.seed, self.n_used, self.seen, self.st = task, seed, 0, set(), {}

    def pull(self, a):
        assert self.n_used < self.t.budget
        self.n_used += 1
        r = self.st.setdefault(a, random.Random(sid("obs", self.t.uid, self.seed, a)))
        q = self.t.qualities[a]
        p = min(1.0, max(0.0, q + r.uniform(-self.t.noise, self.t.noise) * 0.3))
        self.seen.add(a)
        return 1.0 if r.random() < p else 0.0


def ev(e, env, lib, n):
    k = e[0]
    if k == "c":
        return [float(e[1])] * n
    if k == "f":
        return env[e[1]]
    if k == "L":
        return ev(lib[e[1]], env, lib, n)
    a = [ev(x, env, lib, n) for x in e[1:]]
    f = {"add": lambda x, y: x + y, "sub": lambda x, y: x - y, "mul": lambda x, y: x * y,
         "div": lambda x, y: x / y if abs(y) > 1e-9 else x, "min": min, "max": max,
         "sqrt": lambda x: math.sqrt(abs(x)), "log": lambda x: math.log1p(abs(x)), "neg": lambda x: -x,
         "inv": lambda x: 1.0 / x if abs(x) > 1e-9 else 0.0, "ifpos": lambda x, y, z: y if x > 0 else z}[k]
    out = [f(*vals) for vals in zip(*a)]
    return [x if math.isfinite(x) else 0.0 for x in out]


def text(e):
    if e[0] == "c":
        return repr(round(float(e[1]), 4))
    if e[0] in ("f", "L"):
        return e[1]
    return e[0] + "(" + ", ".join(text(x) for x in e[1:]) + ")"


def play(prog, task, seed):
    n, B = task.n, task.budget
    o = Oracle(task, seed)
    rng = random.Random(sid("algo", task.uid, seed))
    lib = prog.get("lib_used", {})
    ts_needed = "ts" in text(prog["S"]) or any("ts" in text(v) for v in lib.values())
    P_ = [0] * n
    W = [0.0] * n

    def env(t):
        m = [(W[i] + 1.0) / (P_[i] + 2.0) for i in range(n)]
        d = {"m": m, "p": [float(x) for x in P_], "w": W[:], "t": [float(t + 1)] * n, "r": [float(B - t)] * n, "B": [float(B)] * n,
             "n": [float(n)] * n, "u": [rng.random() for _ in range(n)], "sd": [math.sqrt(m[i] * (1 - m[i]) / (P_[i] + 1.0)) for i in range(n)]}
        d["ts"] = [rng.betavariate(W[i] + 1.0, P_[i] - W[i] + 1.0) for i in range(n)] if ts_needed else m
        return d

    for t in range(B):
        s = ev(prog["S"], env(t), lib, n)
        best_i = 0
        for j in range(1, n):
            if s[j] > s[best_i]:
                best_i = j
        P_[best_i] += 1
        W[best_i] += o.pull(best_i)
    f = ev(prog["F"], env(B), lib, n)
    cand = [i for i in range(n) if P_[i] > 0] or [0]
    choice = cand[0]
    for j in cand[1:]:
        if (f[j], P_[j]) > (f[choice], P_[choice]):
            choice = j
    return task.qualities[choice] / max(task.qualities)


def t_orig():
    t = P["test"]
    return [make_task(d, t["salt"], "test_orig", i, t["orig_budget"]) for d in ("REPAIR", "MATH", "CAUSAL") for i in range(t["orig_per_domain"])], t["orig_seeds"]


# ------------------------------------------------------------------ 1. preregistration integrity
meta = R["meta"]
smoke = meta.get("smoke")
if smoke and "--allow-smoke" not in sys.argv:
    check("not a smoke run", False, "smoke run")
head = meta["git_head"]
blob = subprocess.run(["git", "-C", str(repo), "show", f"{head}:experiments/stage_11/prereg/PREREGISTRATION.json"], capture_output=True)
check("prereg file exists in the run's commit", blob.returncode == 0, head)
if blob.returncode == 0:
    check("prereg hash recorded by run == committed prereg", hashlib.sha256(blob.stdout).hexdigest() == meta["prereg_sha256"])
check("run tree was clean (frozen code)", meta["git_dirty"] is False or smoke, f"git_dirty={meta['git_dirty']}")
anc = subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", head, "HEAD"])
check("run commit is an ancestor of repository HEAD", anc.returncode == 0)

# ------------------------------------------------------------------ 2. lineage chains + test-salt isolation
salt = P["test"]["salt"]
n_chain = 0
leak = False
for arm in P["arms"]:
    for rep in range(P["replicates"]):
        d = run / "lineages" / arm / f"rep{rep}"
        for f in d.glob("*.json"):
            if salt in f.read_text():
                leak = True
        if arm == "LEGACY":
            continue
        prev = "GENESIS:" + hashlib.sha256(json.dumps(P["search"], sort_keys=True).encode()).hexdigest()
        ok = True
        for g in range(P["search"]["G"]):
            c = json.loads((d / f"G{g}.json").read_text())
            body = {k: v for k, v in c.items() if k != "hash"}
            ok &= c["prev_hash"] == prev and hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest() == c["hash"]
            prev = c["hash"]
        fin = json.loads((d / "FINAL.json").read_text())
        ok &= fin["final_hash"] == prev and fin["incumbent"] == c["state"]["incumbent"]
        n_chain += ok
        if not ok:
            check(f"chain {arm}/rep{rep}", False)
check("all DSL lineage hash chains valid", n_chain == (len(P["arms"]) - 1) * P["replicates"], f"{n_chain} chains")
check("untouched test salt absent from all lineage artifacts", not leak)

# ------------------------------------------------------------------ 3. independent re-scoring on T_orig
tasks, seeds = t_orig()
mism = 0
rescored = 0
finals = {}
for arm in P["arms"]:
    finals[arm] = []
    for rep in range(P["replicates"]):
        fin = json.loads((run / "lineages" / arm / f"rep{rep}" / "FINAL.json").read_text())["incumbent"]
        finals[arm].append(fin["id"])
        if arm == "LEGACY":
            continue
        mine = [play(fin, t, s) for t in tasks for s in seeds]
        theirs = R["test_scores_T_orig"][fin["id"]]
        rescored += 1
        if len(mine) != len(theirs) or any(abs(a - b) > 1e-12 for a, b in zip(mine, theirs)):
            mism += 1
SEEDS = {"greedy": {"S": ["f", "m"]}, "thompson": {"S": ["f", "ts"]},
         "ucb1": {"S": ["add", ["f", "m"], ["mul", ["c", 1.0], ["sqrt", ["div", ["log", ["f", "t"]], ["add", ["f", "p"], ["c", 1.0]]]]]]}}
for k, v in SEEDS.items():
    mine = [play({"S": v["S"], "F": ["f", "m"], "lib_used": {}}, t, s) for t in tasks for s in seeds]
    m = sum(mine) / len(mine)
    rescored += 1
    if abs(m - R["fixed_baselines"]["dsl_" + k]["T_orig"]) > 1e-12:
        mism += 1
check("independent re-scoring of DSL finals + DSL baselines matches exactly", mism == 0, f"{rescored} programs, {mism} mismatches; legacy mechanisms not re-scored")

# ------------------------------------------------------------------ 4. statistics recount
means = {a: [sum(R["test_scores_T_orig"][i]) / len(R["test_scores_T_orig"][i]) for i in finals[a]] for a in P["arms"]}
ok = all(abs(x - y) < 1e-12 for a in P["arms"] for x, y in zip(means[a], R["descriptive"][a]["test_T_orig_mean_per_rep"]))
check("per-replicate arm means recomputed from raw scores", ok)
bf = max(v["T_orig"] for v in R["fixed_baselines"].values())
mu = lambda xs: sum(xs) / len(xs)  # noqa: E731
exp = {"H1_S11_vs_best_fixed": mu(means["S11"]) - bf, "H2_S11_vs_LEGACY": mu(means["S11"]) - mu(means["LEGACY"]),
       "H3_S11_vs_RAND": mu(means["S11"]) - mu(means["RAND"]), "H4_S11_vs_NOLIB": mu(means["S11"]) - mu(means["NOLIB"]),
       "H5_S11_vs_NOTARGET": mu(means["S11"]) - mu(means["NOTARGET"])}
check("H1-H5 mean differences recomputed", all(abs(exp[k] - R["tests"][k]["mean_diff"]) < 1e-12 for k in exp),
      {k: round(v, 5) for k, v in exp.items()})
gv = R["gate_validity_raw"]
check("H6 counts recomputed", sum(x["stat_retain"] for x in gv["null"]) == R["H6_gate_validity"]["stat_gate_false_retains"]
      and sum(x["naive_retain"] for x in gv["null"]) == R["H6_gate_validity"]["naive_rule_false_retains"])
comp = set()
for arm in P["arms"]:
    for rep in range(P["replicates"]):
        d = run / "lineages" / arm / f"rep{rep}"
        if arm == "LEGACY":
            gens = json.loads((d / "FINAL.json").read_text())["generations"]
            comp.add((sum(g["candidates_evaluated"] for g in gens), sum(g["dev_runs"] for g in gens), sum(g["val_runs"] for g in gens)))
        else:
            rs = [json.loads((d / f"G{g}.json").read_text())["record"]["compute"] for g in range(P["search"]["G"])]
            comp.add((sum(r["dev_candidate_evals"] for r in rs), sum(r["dev_runs"] for r in rs), sum(r["val_runs"] for r in rs)))
check("equal compute across all arms and replicates (candidate evals, dev runs, val runs)", len(comp) == 1, sorted(comp))

ok_all = all(c["ok"] for c in checks)
print(json.dumps({"verdict": "PASS" if ok_all else "FAIL", "n_checks": len(checks), "failed": [c for c in checks if not c["ok"]],
                  "checks": checks}, indent=1, default=str))
sys.exit(0 if ok_all else 1)
