#!/usr/bin/env python3
"""End-to-end fixture run. sudo python3 -m independent_eval.demo

Fixture tasks and toy candidates only. This is not a confirmatory experiment.
"""
from __future__ import annotations

import json

from .common import Ctx, digest
from .deployment import Deployment
from .verify_release import verify

FIRST = "def choose_arm(n_arms, budget, pull, rng):\n    pull(0)\n    return 0\n"
GREEDY = """
def choose_arm(n_arms, budget, pull, rng):
    seen = {}
    for _ in range(budget):
        i = rng.randrange(n_arms)
        seen.setdefault(i, []).append(pull(i))
    return max(sorted(seen), key=lambda i: sum(seen[i]) / len(seen[i]))
"""
UCB = {"strategy": "ucb", "ucb_c": 0.7, "prior": 0.5, "warmup": 1}


def pipeline(dep: Deployment, split: str = "confirmatory", seeds=(11, 12)) -> dict:
    dep.submit("a.json", {"name": "first-arm", "kind": "program", "spec": FIRST})
    dep.submit("b.json", {"name": "random-then-greedy", "kind": "program", "spec": GREEDY})
    dep.submit("c.json", {"name": "ucb", "kind": "param", "spec": {"id": "my-ucb", **UCB}})
    dep.register()
    ev = dep.evaluate(split, seeds=list(seeds))
    sid = ev["session"]
    dep.score(split, sid)
    adj, ana = dep.adjudicate(sid), dep.analyse(sid)
    r = dep.run_role("registrar", "registrar", "unblind", "r1", sid)
    return {"session": sid, "evaluation": ev, "adjudication": adj["verdict"], "analysis": ana, "unblind_rc": r.returncode}


def release(dep: Deployment, split: str, sid: str) -> list:
    b = {"session": sid, "dataset_root": dep.body("custodian", "manifest.json")["splits"][split]["root"],
         "analysis_sha256": digest(dep.body("analyst", f"analysis_{sid}.json"))}
    dep.operator("release", session=sid, grant=dep.grant("RELEASE_HOLDOUT", split, b, "operator"))
    return verify(Ctx(str(dep.state), "operator"), split)


if __name__ == "__main__":
    d = Deployment()
    try:
        out = pipeline(d)
        out["release_problems"] = release(d, "confirmatory", out["session"])
        print(json.dumps(out, indent=1))
    finally:
        d.close()
