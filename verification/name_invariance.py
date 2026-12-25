#!/usr/bin/env python3
"""rename_delta: does a score change when only names change?

Definition. For a policy p, a task name s and a renaming r (another id, an extra field that nothing reads, the same fields in another order):

    delta(p, s, r) = V(r(p), s) - V(p, s)          rename_delta = max |delta| over all cases in governance/rename_cases.json

V is evaluate_policy(..., naming=NEUTRAL)["improvement"]; for mechanisms it is evaluate_mechanism(..., naming=NEUTRAL)["mean_quality"]. Seeds, tasks,
budgets and everything else are the same in both runs. Values are IEEE-754 doubles; nothing is rounded, and 0.0 means equal bit for bit. The whole
course of the search (every candidate's score, in order) and the number of task runs must be equal too, not only the final value.

A constant would also give 0.0. So the check fails unless the published measurement shows a difference on the same cases (the check can see the
problem), different policies and mechanisms get different values, and the tasks matter.

It says nothing about selection bias, the winner's curse, or whether an improvement is real. It changes no published result: the published
measurement stays the default. Exit code 0 only if everything holds. `--raw FILE` writes every score.

    python3 -I -S -B "$PWD/verification/name_invariance.py"          only this way: without an approval, no other start is accepted
"""
import argparse, hashlib, json, platform, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT))          # last: a file there must not replace a standard module
from improver.evaluation_engine import evaluator as E
from improver.invention_engine.invent import GRAMMAR
from run_rsix import BASELINE_MECHANISM, baseline_policy

CASES = json.loads((ROOT / "governance/rename_cases.json").read_text()); SET = CASES["settings"]
turn = lambda d, k: dict((list(d.items())[k % len(d):] + list(d.items())[:k % len(d)])[::-1 if k % 2 else 1])


def run_policy(p, salt, naming):
    r = E.evaluate_policy(p, salt, dev_per_domain=SET["dev_per_domain"], seeds=SET["seeds"], naming=naming)
    return r["improvement"], [h["score"] for h in r["history"]], r["evals"], r["baseline"]


def renamed(p, k, name):
    return turn({**p, "id": name, "unread_note": k, "operator_weights": turn(p["operator_weights"], k + 1)}, k + 2)


def check():
    g0 = baseline_policy(); rows = []; first = {}
    def compare(kind, thing, salt, name, a, b, naming):
        rows.append({"kind": kind, "of": thing, "task_name": salt, "name": name, "measurement": naming or "published", "original": a[0].hex(), "renamed": b[0].hex(), "delta": b[0] - a[0], "same_course": a[1:] == b[1:]}); return b[0] - a[0]
    for title, change in CASES["policies"].items():
        for salt in CASES["salts"]:
            for naming in (E.NEUTRAL, None):
                p = {**g0, **change}; a = first[title, salt, naming] = run_policy(p, salt, naming)
                for k, name in enumerate(CASES["policy_names"]): compare("policy", title, salt, name, a, run_policy(renamed(p, k, name), salt, naming), naming)
    fill = {"warmup": 1, "ucb_c": 1.0, "prior": .5, "eps0": .5, "decay": .1, "tau": .5, "drop_frac_inv": 2}; tasks = E.make_task_suite(CASES["salts"][0], "dev", SET["dev_per_domain"], 16); scores = {}
    mechanisms = {"parameters": BASELINE_MECHANISM, **{t: {"kind": "program", "code": GRAMMAR[t].format(**fill)} for t in sorted(GRAMMAR)}}
    def run_mechanism(m, naming):
        r = E.evaluate_mechanism(m, tasks, SET["seeds"], naming); return r["mean_quality"], r["by_domain"], r["oracle_calls"]
    for title, m in mechanisms.items():
        for naming in (E.NEUTRAL, None):
            a = run_mechanism({**m, "id": "original"}, naming); scores[title, naming] = a[0]
            for k, name in enumerate(CASES["mechanism_names"]): compare("mechanism", title, CASES["salts"][0], name, a, run_mechanism(turn({**m, "id": name, "unread_note": k}, k), naming), naming)
    neutral, old = ([r for r in rows if r["measurement"] == m] for m in (E.NEUTRAL, "published")); biggest = lambda rs, kind: max(abs(r["delta"]) for r in rs if r["kind"] == kind)
    others = [{**g0, "invention_quota": 0}, {**g0, "invention_quota": 8}, {**g0, "eval_budget": 12}]        # not a smaller discovery budget: that only cuts parameter candidates, which cannot win at 16 looks, so nothing changes
    out = {"rename_delta": max(abs(r["delta"]) for r in neutral), "same_course": all(r["same_course"] for r in neutral), "cases": len(neutral), "expected_cases": len(CASES["policies"]) * len(CASES["salts"]) * len(CASES["policy_names"]) + len(mechanisms) * len(CASES["mechanism_names"]),
           "published_measurement_policy_delta": biggest(old, "policy"), "published_measurement_mechanism_delta": biggest(old, "mechanism"),
           "different_policies_differ": sum(any(run_policy(p, s, E.NEUTRAL)[0] != first["g0", s, E.NEUTRAL][0] for s in CASES["salts"]) for p in others), "different_policies_tried": len(others),
           "different_mechanism_values": len({v for (_, n), v in scores.items() if n}), "different_task_values": min(len({first[t, s, E.NEUTRAL][i] for s in CASES["salts"]}) for t in CASES["policies"] for i in (0, 3)),
           "parameters_can_matter": len({x for s in CASES["salts"] for x in first["g0 with 40 looks and no programs", s, E.NEUTRAL][1]}) > 2 * len(CASES["salts"])}
    out["ok"] = (out["rename_delta"] == 0.0 and out["same_course"] and out["cases"] == out["expected_cases"] and out["published_measurement_policy_delta"] > 0 and out["published_measurement_mechanism_delta"] > 0
                 and out["different_policies_differ"] == len(others) and out["different_mechanism_values"] >= 3 and out["different_task_values"] == len(CASES["salts"]) and out["parameters_can_matter"])
    return out, rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--raw", type=Path); a = ap.parse_args(); out, rows = check()
    if a.raw:
        code = {n: hashlib.sha256((ROOT / n).read_bytes()).hexdigest() for n in ("improver/evaluation_engine/evaluator.py", "improver/invention_engine/invent.py", "improver/candidate_generation/generator.py", "governance/rename_cases.json")}
        a.raw.write_text(json.dumps({"summary": out, "python": platform.python_version(), "machine": platform.machine(), "settings": SET, "code_sha256": code, "rows": rows}, indent=1) + "\n")
    print(json.dumps(out, indent=1)); raise SystemExit(not out["ok"])
