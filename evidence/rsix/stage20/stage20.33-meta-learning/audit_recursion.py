#!/usr/bin/env python3
"""Forensic check of a recursion run: is it really recursive, is the ancestry whole, do the same inputs give the same generations?

    python3 -B audit_recursion.py explore-recursion.json [--again N]     N: learn so many lineages again and compare every generation
"""
import argparse, hashlib, json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[3]))
from improver.meta_improver import policy as P
import recursion, recursion_arms

plain = lambda x: json.loads(json.dumps(x))


def check(d):
    errors, table, first = [], [], P.original()
    for r in d["rows"]:
        policy, attempts = first, 0
        for i, s in enumerate(r["steps"]):
            where = f"{r['arm']}/{r['lineage']}/g{i + 1}"; steer = s.get("steer", s.get("steered_by")); new = P.check(s["policy"]); gate = s.get("exam"); diff = gate["mean_diff"] if gate else s.get("exam_difference")
            if s["generation"] != i + 1: errors.append(f"{where}: generation missing or out of order")
            if r["arm"] in ("recursive", "no inheritance") and steer != policy["id"]: errors.append(f"{where}: not steered by the policy adopted last")
            if r["arm"] in ("fixed", "frozen parent") and steer != first["id"]: errors.append(f"{where}: control not steered by the original")
            if s["adopted"]:
                if new["parent_sha256"] != P.sha(policy) or new["generation"] != policy["generation"] + 1: errors.append(f"{where}: wrong parent")
                if not diff or diff <= 0: errors.append(f"{where}: adopted without a positive exam")
                if gate and (gate["lower_bound"] <= 0 or gate["reason"] != "eligible"): errors.append(f"{where}: adopted against the exam")
            elif new != policy: errors.append(f"{where}: policy changed without adoption")
            elif gate and gate["reason"] == "eligible": errors.append(f"{where}: passed but not adopted")
            if gate:
                attempts += 1
                if gate["attempt"] != attempts: errors.append(f"{where}: attempts miscounted")
            if s["adopted"]: attempts = 0
            table.append({"where": where, "parent": policy["id"], "parent_sha256": P.sha(policy), "steered_by": steer, "steered_by_generation": policy["generation"] if steer == policy["id"] else 0 if steer == first["id"] else None,
                          "exam_difference": diff, "adopted": s["adopted"], "policy": new["id"], "policy_sha256": P.sha(new), "searches": s["searches"]})
            policy = new
    return errors, table


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("run", type=Path); ap.add_argument("--again", type=int, default=0); a = ap.parse_args(); raw = a.run.read_bytes(); d = json.loads(raw)
    errors, table = check(d); again = d["rows"][:: max(1, len(d["rows"]) // a.again + 1)][:a.again] if a.again else []
    with ProcessPoolExecutor(5) as pool:
        new = list(pool.map(recursion_arms.lineage, [(d["name"], r["arm"], r["lineage"], d["generations"]) for r in again])) if "name" in d else list(pool.map(recursion.lineage, [(r["arm"], r["lineage"]) for r in again]))
    equal = sum(plain(x["steps"]) == y["steps"] for x, y in zip(new, again)); errors += [] if equal == len(again) else ["a lineage did not repeat"]
    steered = [t for t in table if t["where"].startswith("recursive/")]; out = {"run": a.run.name, "sha256": hashlib.sha256(raw).hexdigest(), "errors": errors, "lineages_repeated_exactly": f"{equal} of {len(again)}",
        "recursive_searches_steered_by_a_learned_policy": sum(bool(t["steered_by_generation"]) for t in steered), "recursive_searches": len(steered), "generations": table}
    a.run.with_name(a.run.stem + "-audit.json").write_text(json.dumps(out, indent=1) + "\n"); print({k: v for k, v in out.items() if k != "generations"}); raise SystemExit(bool(errors))


if __name__ == "__main__":
    main()
