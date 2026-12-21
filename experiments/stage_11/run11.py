#!/usr/bin/env python3
"""Stage 11 preregistered experiment runner.

  python3 -I run11.py PREREG.json OUTDIR [--smoke]

Phases (all decisions are made before the untouched test suites are generated):
  1. lineages      every DSL arm x replicate (search11.run_lineage), plus LEGACY (legacy11)
  2. test          the final incumbent of every lineage, every per-generation incumbent, and the fixed
                   baselines, on the untouched test suites (T_orig, T_budget, T_transfer)
  3. gate validity (E3) null twins and a positive control; legacy-style rules for comparison
  4. continuity    (E5) supervisor SIGKILL mid-lineage, resume in a fresh process, compare hashes;
                   a tampered checkpoint must be refused
  5. analysis      H1-H8 exactly as preregistered -> RESULTS.json, REPORT.md
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import signal
import subprocess
import sys
import time
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))
import core11 as C  # noqa: E402
import search11 as S  # noqa: E402
import legacy11  # noqa: E402

PRE = None
OUT = None


def H(b):
    return hashlib.sha256(b).hexdigest()


def _init(pre, out):
    global PRE, OUT
    PRE, OUT = pre, out


# ----------------------------------------------------------------------------- phase 1
def _lineage(job):
    arm, rep = job
    t0 = time.time()
    if arm == "LEGACY":
        f = legacy11.run_lineage(PRE["search"], rep, OUT / "lineages")
    else:
        f = S.run_lineage(PRE["search"], arm, rep, OUT / "lineages")
    return arm, rep, round(time.time() - t0, 1)


# ----------------------------------------------------------------------------- phase 2
def test_suites():
    t = PRE["test"]
    return {
        "T_orig": (C.suite(t["salt"], "test_orig", C.ORIG_DOMAINS, t["orig_per_domain"], t["orig_budget"]), t["orig_seeds"]),
        "T_budget": (C.suite(t["salt"], "test_budget", C.ORIG_DOMAINS, t["budget_per_domain"], t["budget_budget"]), t["budget_seeds"]),
        "T_transfer": (C.suite(t["salt"], "test_transfer", C.TRANSFER_DOMAINS, t["transfer_per_domain"], t["transfer_budget"]), t["transfer_seeds"]),
    }


def _test_one(job):
    key, mech = job
    out = {}
    for name, (tasks, seeds) in test_suites().items():
        ev = C.evaluate(mech, tasks, seeds)
        out[name] = {"mean": ev["mean"], "scores_sha256": H(json.dumps([round(x, 12) for x in ev["scores"]]).encode()),
                     "n": ev["n_runs"], "scores": ev["scores"] if name == "T_orig" else None}
    return key, out


def load_mech(q):
    if q.get("kind") == "dsl":
        return S._from_jsonable(q)
    return q


# ----------------------------------------------------------------------------- phase 3
def gate_validity(cfg):
    g = PRE["gate_validity"]
    s = PRE["search"]
    res = {"null": [], "positive": []}
    base = C.SEED_PROGRAMS["greedy"]
    twin = C.dsl(("add", base["S"], ("mul", ("c", 1e-6), ("f", "u"))), name="greedy_random_ties", origin="null_twin")
    worse = C.SEED_PROGRAMS["ucb1"]
    for k in range(g["n_null"]):
        val = C.suite(f"{g['salt']}|{k}", "val", C.ORIG_DOMAINS, s["val_per_domain"], s["budget"])
        a, b = (base, twin) if k % 2 == 0 else (twin, base)  # incumbent/candidate roles alternate
        va = C.evaluate(a, val, s["val_seeds"]); vb = C.evaluate(b, val, s["val_seeds"])
        d = [y - x for x, y in zip(va["scores"], vb["scores"])]
        lb = S.paired_lower_bound(d, s["alpha"], s["n_boot"], C._seed_int("nullboot", k))
        res["null"].append({"k": k, "mean_diff": sum(d) / len(d), "lb": lb, "stat_retain": lb > 0, "naive_retain": vb["mean"] > va["mean"]})
    for k in range(g["n_positive"]):
        val = C.suite(f"{g['salt']}|pos|{k}", "val", C.ORIG_DOMAINS, s["val_per_domain"], s["budget"])
        va = C.evaluate(worse, val, s["val_seeds"]); vb = C.evaluate(base, val, s["val_seeds"])
        d = [y - x for x, y in zip(va["scores"], vb["scores"])]
        lb = S.paired_lower_bound(d, s["alpha"], s["n_boot"], C._seed_int("posboot", k))
        res["positive"].append({"k": k, "mean_diff": sum(d) / len(d), "lb": lb, "stat_retain": lb > 0})
    # legacy rule on the legacy evaluator: same mechanism, two ids, "candidate > incumbent" on holdout
    from improver.evaluation_engine.evaluator import evaluate_mechanism, make_task_suite
    leg = []
    m = dict(C.LEGACY_BASELINES["legacy_baseline_eps0.3"])
    for k in range(g["n_null"]):
        hold = make_task_suite(f"{g['salt']}|legacy|{k}", "hold", s["val_per_domain"], budget=s["budget"])
        a = evaluate_mechanism(dict(m, id=f"inc{k}"), hold, s["val_seeds"])["mean_quality"]
        b = evaluate_mechanism(dict(m, id=f"cand{k}"), hold, s["val_seeds"])["mean_quality"]
        leg.append(b > a)
    res["legacy_rule_same_mechanism_two_ids_adopt_rate"] = sum(leg) / len(leg)
    return res


# ----------------------------------------------------------------------------- phase 4
def continuity():
    arm, rep = PRE["continuity"]["arm"], PRE["continuity"]["rep"]
    d = OUT / "continuity"
    d.mkdir(parents=True, exist_ok=True)
    kill_after = PRE["continuity"]["kill_when_checkpoint_exists"]
    code = (f"import sys,json; sys.path.insert(0,{str(HERE/'src')!r}); import search11 as S; "
            f"cfg=json.load(open({str(OUT/'prereg_frozen.json')!r}))['search']; S.run_lineage(cfg,{arm!r},{rep},__import__('pathlib').Path({str(d)!r}))")
    p1 = subprocess.Popen([sys.executable, "-I", "-c", code])
    ck = d / arm / f"rep{rep}" / f"G{kill_after}.json"
    t0 = time.time()
    while not ck.exists() and p1.poll() is None and time.time() - t0 < 3600:
        time.sleep(0.05)
    time.sleep(0.5)  # land the kill inside the next generation
    alive_at_kill = p1.poll() is None
    if alive_at_kill:
        os.kill(p1.pid, signal.SIGKILL)
    rc1 = p1.wait()
    present = sorted(x.name for x in (d / arm / f"rep{rep}").glob("G*.json"))
    p2 = subprocess.Popen([sys.executable, "-I", "-c", code])
    p2.wait()
    ref = OUT / "lineages" / arm / f"rep{rep}"
    same = all((ref / f"G{g}.json").read_bytes() == (d / arm / f"rep{rep}" / f"G{g}.json").read_bytes() for g in range(PRE["search"]["G"]))
    fin_same = json.loads((ref / "FINAL.json").read_text())["final_hash"] == json.loads((d / arm / f"rep{rep}" / "FINAL.json").read_text())["final_hash"]
    # tamper: edit one checkpoint body without fixing its hash -> resume must refuse
    td = OUT / "continuity_tamper"
    import shutil
    shutil.copytree(d, td, dirs_exist_ok=True)
    victim = td / arm / f"rep{rep}" / "G1.json"
    j = json.loads(victim.read_text()); j["record"]["gate"]["retained"] = not j["record"]["gate"]["retained"]
    victim.write_text(json.dumps(j, sort_keys=True))
    (td / arm / f"rep{rep}" / "FINAL.json").unlink()
    code_t = code.replace(repr(str(d)), repr(str(td)))
    p3 = subprocess.run([sys.executable, "-I", "-c", code_t], capture_output=True, text=True)
    return {"p1_pid": p1.pid, "p1_alive_when_killed": alive_at_kill, "p1_rc": rc1, "kill": "supervisor SIGKILL",
            "checkpoints_present_after_kill": present, "p2_pid": p2.pid, "p2_pid_differs": p2.pid != p1.pid, "p2_rc": p2.returncode,
            "all_checkpoints_byte_identical_to_uninterrupted": same, "final_hash_identical": fin_same,
            "tampered_checkpoint_refused": p3.returncode != 0 and "chain broken" in (p3.stderr + p3.stdout)}


# ----------------------------------------------------------------------------- statistics
def boot_mean_lb_p(xs, seed, n=10000, alpha=0.05):
    rng = random.Random(seed)
    k = len(xs)
    ms = sorted(sum(xs[rng.randrange(k)] for _ in range(k)) / k for _ in range(n))
    return ms[int(alpha * n)], sum(1 for m in ms if m <= 0) / n


def boot_diff_lb_p(a, b, seed, n=10000, alpha=0.05):
    rng = random.Random(seed)
    ms = sorted(sum(a[rng.randrange(len(a))] for _ in a) / len(a) - sum(b[rng.randrange(len(b))] for _ in b) / len(b) for _ in range(n))
    return ms[int(alpha * n)], sum(1 for m in ms if m <= 0) / n


def clopper_pearson_upper(k, n, alpha=0.05):
    lo, hi = k / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        # P(X <= k | p=mid)
        cdf = sum(math.comb(n, i) * mid ** i * (1 - mid) ** (n - i) for i in range(k + 1))
        if cdf > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def holm(ps, alpha):
    order = sorted(ps, key=lambda k: ps[k])
    out, stop = {}, False
    for i, k in enumerate(order):
        thr = alpha / (len(order) - i)
        rej = (not stop) and ps[k] <= thr
        if not rej:
            stop = True
        out[k] = {"p": ps[k], "threshold": thr, "rejected_null": rej}
    return out


# ----------------------------------------------------------------------------- main
def main():
    global PRE, OUT
    pre_path, OUT = Path(sys.argv[1]), Path(sys.argv[2])
    raw = pre_path.read_bytes()
    PRE = json.loads(raw)
    if "--smoke" in sys.argv:
        PRE["search"].update(PRE["smoke_overrides"]["search"]); PRE["test"].update(PRE["smoke_overrides"]["test"])
        PRE["gate_validity"].update(PRE["smoke_overrides"]["gate_validity"])
        PRE["continuity"].update(PRE["smoke_overrides"].get("continuity", {}))
    OUT.mkdir(parents=True, exist_ok=False)
    (OUT / "prereg_frozen.json").write_text(json.dumps(PRE, indent=1, sort_keys=True))
    meta = {"prereg_sha256": H(raw), "smoke": "--smoke" in sys.argv, "start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "python": sys.version.split()[0], "cpus": os.cpu_count(),
            "git_head": subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
            "git_dirty": bool(subprocess.run(["git", "-C", str(HERE), "status", "--porcelain", "."], capture_output=True, text=True).stdout.strip())}
    assert PRE["test"]["salt"] != PRE["search"]["search_salt"]
    arms = PRE["arms"]
    jobs = [(a, r) for a in arms for r in range(PRE["replicates"])]
    print(f"phase 1: {len(jobs)} lineages", flush=True)
    t0 = time.time()
    with Pool(PRE["workers"], initializer=_init, initargs=(PRE, OUT)) as pool:
        times = pool.map(_lineage, jobs, chunksize=1)
    meta["phase1_seconds"] = round(time.time() - t0, 1)

    # collect lineage outcomes (decisions are final from here on)
    lineages = {}
    for a, r in jobs:
        d = OUT / "lineages" / a / f"rep{r}"
        fin = json.loads((d / "FINAL.json").read_text())
        if a == "LEGACY":
            gens = fin["generations"]
            lineages[(a, r)] = {"final": fin["incumbent"], "per_gen": None, "retained": sum(g["adopted"] for g in gens),
                                "compute": {"dev_candidate_evals": sum(g["candidates_evaluated"] for g in gens),
                                            "dev_runs": sum(g["dev_runs"] for g in gens), "val_runs": sum(g["val_runs"] for g in gens)},
                                "records": gens}
        else:
            recs = [json.loads((d / f"G{g}.json").read_text()) for g in range(PRE["search"]["G"])]
            comp = {k: sum(c["record"]["compute"][k] for c in recs) for k in ("dev_candidate_evals", "dev_runs", "val_runs", "oracle_calls")}
            lineages[(a, r)] = {"final": fin["incumbent"], "per_gen": [c["state"]["incumbent"] for c in recs],
                                "retained": sum(c["record"]["gate"]["retained"] for c in recs), "compute": comp,
                                "library_final": fin["library"], "records": [c["record"] for c in recs]}

    # phase 2: untouched test
    print("phase 2: test", flush=True)
    tjobs, seen = [], set()
    for (a, r), L in lineages.items():
        for i, q in enumerate([L["final"]] + (L["per_gen"] or [])):
            key = q["id"]
            if key not in seen:
                seen.add(key); tjobs.append((key, load_mech(q)))
    fixed = {**{f"dsl_{k}": v for k, v in C.SEED_PROGRAMS.items()}, **C.LEGACY_BASELINES}
    for k, v in fixed.items():
        tjobs.append(("FIXED:" + k, v))
    t0 = time.time()
    with Pool(PRE["workers"], initializer=_init, initargs=(PRE, OUT)) as pool:
        tres = dict(pool.map(_test_one, tjobs, chunksize=1))
    meta["phase2_seconds"] = round(time.time() - t0, 1)

    print("phase 3: gate validity", flush=True)
    gv = gate_validity(PRE)
    print("phase 4: continuity", flush=True)
    cont = continuity()

    # phase 5: analysis
    A = PRE["analysis"]
    score = lambda q, suite="T_orig": tres[q["id"]][suite]["mean"]  # noqa: E731
    per_arm = {a: [score(lineages[(a, r)]["final"]) for r in range(PRE["replicates"])] for a in arms}
    fixed_scores = {k: {s: tres["FIXED:" + k][s]["mean"] for s in ("T_orig", "T_budget", "T_transfer")} for k in fixed}
    best_fixed = max(fixed_scores, key=lambda k: fixed_scores[k]["T_orig"])
    bf = fixed_scores[best_fixed]["T_orig"]
    tests = {}
    lb, p = boot_mean_lb_p([x - bf for x in per_arm["S11"]], 1)
    tests["H1_S11_vs_best_fixed"] = {"mean_diff": sum(per_arm["S11"]) / len(per_arm["S11"]) - bf, "lb95": lb, "p": p, "best_fixed": best_fixed}
    for i, (h, other) in enumerate([("H2_S11_vs_LEGACY", "LEGACY"), ("H3_S11_vs_RAND", "RAND"), ("H4_S11_vs_NOLIB", "NOLIB"), ("H5_S11_vs_NOTARGET", "NOTARGET")]):
        lb, p = boot_diff_lb_p(per_arm["S11"], per_arm[other], 10 + i)
        tests[h] = {"mean_diff": sum(per_arm["S11"]) / len(per_arm["S11"]) - sum(per_arm[other]) / len(per_arm[other]), "lb95": lb, "p": p}
    hl = holm({k: v["p"] for k, v in tests.items()}, A["family_alpha"])
    for k in tests:
        tests[k].update(hl[k]); tests[k]["verdict"] = "SUPPORTED" if hl[k]["rejected_null"] else "NOT SUPPORTED"
    nulls = gv["null"]; ks = sum(x["stat_retain"] for x in nulls); kn = sum(x["naive_retain"] for x in nulls)
    pos = gv["positive"]; kp = sum(x["stat_retain"] for x in pos)
    h6 = {"null_n": len(nulls), "stat_gate_false_retains": ks, "stat_gate_rate": ks / len(nulls), "stat_gate_rate_upper95": clopper_pearson_upper(ks, len(nulls)),
          "naive_rule_false_retains": kn, "naive_rule_rate": kn / len(nulls),
          "legacy_rule_same_mechanism_two_ids_adopt_rate": gv["legacy_rule_same_mechanism_two_ids_adopt_rate"],
          "positive_control_power": kp / len(pos), "positive_n": len(pos)}
    h6["verdict"] = "SUPPORTED" if (h6["stat_gate_rate_upper95"] <= A["h6_max_false_retain_upper95"] and h6["positive_control_power"] >= A["h6_min_power"]) else "NOT SUPPORTED"
    h7 = {}
    for suite in ("T_budget", "T_transfer"):
        bfs = max(fixed_scores, key=lambda k: fixed_scores[k][suite])
        xs = [score(lineages[("S11", r)]["final"], suite) - fixed_scores[bfs][suite] for r in range(PRE["replicates"])]
        lb, p = boot_mean_lb_p(xs, 20 if suite == "T_budget" else 21)
        h7[suite] = {"best_fixed": bfs, "mean_diff": sum(xs) / len(xs), "lb95": lb, "p": p, "exploratory": True}
    h8 = dict(cont)
    h8["verdict"] = "SUPPORTED" if (cont["all_checkpoints_byte_identical_to_uninterrupted"] and cont["final_hash_identical"] and cont["tampered_checkpoint_refused"]
                                    and cont["p1_alive_when_killed"] and cont["p2_pid_differs"] and cont["p1_rc"] == -9) else "NOT SUPPORTED"
    # descriptive
    desc = {}
    for a in arms:
        Ls = [lineages[(a, r)] for r in range(PRE["replicates"])]
        dd = {"test_T_orig_mean_per_rep": per_arm[a], "mean": sum(per_arm[a]) / len(per_arm[a]),
              "retained_per_rep": [L["retained"] for L in Ls], "compute_per_rep": [L["compute"] for L in Ls]}
        if a != "LEGACY":
            dd["test_trajectory_per_rep"] = [[score(q) for q in L["per_gen"]] for L in Ls]
            dd["library_size_final"] = [len(L["library_final"]) for L in Ls]
            dd["final_uses_invented_primitive"] = [bool(L["final"].get("lib_used")) for L in Ls]
            dd["final_programs"] = [{"S": C.to_str(C.from_json(L["final"]["S"])), "F": C.to_str(C.from_json(L["final"]["F"])), "lib_used": {k: C.to_str(C.from_json(v)) for k, v in L["final"].get("lib_used", {}).items()}} for L in Ls]
            hc = [rec["hypothesis_check"] for L in Ls for rec in L["records"] if rec.get("hypothesis_check")]
            if hc:
                ok = [h for h in hc if h["mean_gain_on"] is not None and h["mean_gain_off"] is not None]
                dd["hypothesis_confirmed_rate"] = sum(1 for h in ok if h["mean_gain_on"] > h["mean_gain_off"]) / len(ok) if ok else None
            # retained-but-worse on test (validation/test disagreement)
            bad = 0; tot = 0
            for L in Ls:
                prev = S.initial_state(PRE["search"])["incumbent"]
                for rec, q in zip(L["records"], L["per_gen"]):
                    if rec["gate"]["retained"]:
                        tot += 1; bad += score(q) <= score(prev)
                    prev = q
            dd["retains_total"] = tot; dd["retains_not_better_on_test"] = bad
        desc[a] = dd
    comp_equal = len({json.dumps({k: v for k, v in c.items() if k != "oracle_calls"}, sort_keys=True)
                      for a in arms for c in desc[a]["compute_per_rep"]}) == 1
    results = {"meta": meta, "fixed_baselines": fixed_scores, "best_fixed_T_orig": best_fixed, "tests": tests, "H6_gate_validity": h6,
               "H7_generalization_exploratory": h7, "H8_continuity": h8, "descriptive": desc, "equal_compute_dev_val_runs_all_arms": comp_equal,
               "test_scores_T_orig": {k: v["T_orig"]["scores"] for k, v in tres.items()},
               "test_means": {k: {s: v[s]["mean"] for s in v} for k, v in tres.items()},
               "test_scores_sha256": {k: {s: v[s]["scores_sha256"] for s in v} for k, v in tres.items()},
               "gate_validity_raw": gv}
    meta["end"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    (OUT / "RESULTS.json").write_text(json.dumps(results, indent=1, sort_keys=True, default=str))
    print(json.dumps({"tests": {k: (round(v["mean_diff"], 4), round(v["lb95"], 4), v["verdict"]) for k, v in tests.items()},
                      "H6": {k: h6[k] for k in ("stat_gate_rate", "stat_gate_rate_upper95", "naive_rule_rate", "legacy_rule_same_mechanism_two_ids_adopt_rate", "positive_control_power", "verdict")},
                      "H7": {k: (round(v["mean_diff"], 4), round(v["lb95"], 4)) for k, v in h7.items()}, "H8": h8["verdict"],
                      "arm_means": {a: round(desc[a]["mean"], 4) for a in arms}, "best_fixed": (best_fixed, round(bf, 4)),
                      "retained": {a: desc[a]["retained_per_rep"] for a in arms}, "equal_compute": comp_equal}, indent=1))


if __name__ == "__main__":
    main()
