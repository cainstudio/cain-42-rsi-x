#!/usr/bin/env python3
"""Forge the evidence in copies and check that the offline verifier refuses each one.

"sealed" forgeries also regenerate SHA256SUMS.txt, so checksums alone do not catch them. usage: tamper_test.py [--root DIR]
"""
from __future__ import annotations
import argparse, concurrent.futures, hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path

def edit(work, name, fn):
    p = work / name; o = json.loads(p.read_text()); fn(o); p.write_text(json.dumps(o, indent=2, ensure_ascii=False) + "\n")

def reseal(work):
    m = work / "verification/SHA256SUMS.txt"; names = [l.split(None, 1)[1].strip() for l in m.read_text().splitlines() if l.strip()]
    m.write_text("".join(f"{hashlib.sha256((work / n).read_bytes()).hexdigest()}  {n}\n" for n in names if (work / n).exists()))

def g10_parent(w): edit(w, "generations/G10/lineage.json", lambda o: o.update(parent_generation=7))
def inflate(w):
    for n in ("generational_comparison.json", "generational_comparison_g0_g10.json"):
        def up(rows):
            for r in rows[1:]:
                r["per_seed"] = [x + .2 for x in r["per_seed"]]
                for k in ("mean_quality", "ci95_lo", "ci95_hi"): r[k] += .2
        edit(w, "results/statistics/" + n, up)
    def g5(o):
        o["g5_mean"] += .2; o["delta"] += .2
    edit(w, "results/statistics/g5_vs_g0.json", g5); edit(w, "reports/summary.json", lambda o: o.update(g5_mean=o["g5_mean"] + .2))
def second(w): edit(w, "results/statistics/second_order.json", lambda o: [o.update({k: abs(v) + .5}) for k, v in list(o.items()) if k in ("delta", "delta_mean", "ci95_lo")])
def rename_policy(w):                       # consistent across parent and child, so only running the code again shows it
    for p in (w / "generations").rglob("*.json"): p.write_text(p.read_text().replace("pol_704f87a5", "pol_00000000"))
def drop(w): sorted((w / "inventions/candidates").glob("*.json"))[0].unlink()

FORGERIES = [("summary edited", lambda w: edit(w, "reports/summary.json", lambda o: o.update(g5_mean=.9)), False, False),
             ("invention file deleted", drop, False, False), ("invention file deleted, sealed", drop, True, False),
             ("G10 parent 9 -> 7, sealed", g10_parent, True, False), ("G3 mechanism changed, sealed", lambda w: edit(w, "generations/G3/lineage.json", lambda o: o.update(inherited_mechanism="X")), True, False),
             ("all statistics +0.2, sealed", inflate, True, True), ("second-order result raised, sealed", second, True, True),
             ("policy renamed in all generations, sealed", rename_policy, True, True)]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--root", default="."); root = Path(ap.parse_args().root).resolve()
    def run(job):
        name, forge, sealed, rerun = job
        with tempfile.TemporaryDirectory() as td:
            w = Path(td) / "w"; shutil.copytree(root, w, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"))
            if forge: forge(w)
            if sealed: reseal(w)
            r = subprocess.run([sys.executable, "-B", str(w / "verification/offline_verifier.py"), "--root", str(w)] + ([] if rerun else ["--no-rerun"]), capture_output=True, text=True)
            return name, r.returncode, (json.loads(r.stdout)["errors"] or [""])[0][:150] if r.stdout.startswith("{") else r.stderr[-150:]
    with concurrent.futures.ThreadPoolExecutor(3) as ex: got = list(ex.map(run, [("unchanged copy", None, False, False)] + FORGERIES))
    res = [dict(forgery=n, refused=rc != 0, reason=why) for n, rc, why in got[1:]]
    ok = got[0][1] == 0 and all(r["refused"] for r in res)
    print(json.dumps(dict(ok=ok, unchanged_copy_accepted=got[0][1] == 0, refused=sum(r["refused"] for r in res), forgeries=len(res), results=res), indent=2))
    return not ok

if __name__ == "__main__": raise SystemExit(main())
