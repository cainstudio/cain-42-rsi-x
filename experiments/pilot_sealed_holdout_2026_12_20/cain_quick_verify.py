#!/usr/bin/env python3
"""CAIN-42 quick independent check (Level 1 style, local).

Checks repo identity, required files, SHA256 manifests, and recomputes pilot stats
from saved per-seed records. Does NOT claim scientific validation or RSI proof.
"""
from __future__ import annotations
import json, hashlib, time, platform, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
def sha256(p: Path): return hashlib.sha256(p.read_bytes()).hexdigest()
def git(*args):
    try: return subprocess.check_output(['git',*args], cwd=ROOT, text=True).strip()
    except Exception: return None

def main():
    t0=time.perf_counter()
    checks=[]
    def add(name, status, detail=""):
        checks.append({"name":name,"status":status,"detail":detail})
    add("repo_root", "PASS", str(ROOT))
    commit = git('rev-parse','HEAD')
    add("git_commit", "PASS" if commit else "NOT_RUN", commit or "not a git repo")
    # required files
    req = [
        "experiments/pilot_sealed_holdout_2026_12_20/preregistration.json",
        "experiments/pilot_sealed_holdout_2026_12_20/result.json",
        "experiments/pilot_sealed_holdout_2026_12_20/policy_yield_v2_result.json",
        "experiments/pilot_sealed_holdout_2026_12_20/manifest_sha256.json",
        "experiments/pilot_sealed_holdout_2026_12_20/recompute.py",
        "RSI_PILOT_EVIDENCE_2026-12-20.md",
    ]
    missing=[p for p in req if not (ROOT/p).exists()]
    add("required_files", "PASS" if not missing else "FAIL", f"missing={missing}" if missing else f"n={len(req)}")
    # manifest verification
    manifest_path=ROOT/"experiments/pilot_sealed_holdout_2026_12_20/manifest_sha256.json"
    if manifest_path.exists():
        manifest=json.loads(manifest_path.read_text())
        bad=[]; miss=[]
        for rel, expected in manifest.items():
            p=ROOT/rel
            if not p.exists(): miss.append(rel); continue
            got=sha256(p)
            if got!=expected: bad.append(rel)
        add("manifest_sha256", "PASS" if (not bad and not miss) else "FAIL", f"ok={len(manifest)-len(bad)-len(miss)} bad={len(bad)} missing={len(miss)}")
    else:
        add("manifest_sha256","FAIL","manifest missing")
    # recompute stats from saved per-seed means (no task execution)
    try:
        r=json.loads((ROOT/'experiments/pilot_sealed_holdout_2026_12_20/result.json').read_text())
        ps={k:[x['mean_normalized'] for x in v['per_seed']] for k,v in r['mechanisms'].items()}
        import random
        def mean(xs): return sum(xs)/len(xs)
        def ci(deltas,n=5000,seed=999):
            rng=random.Random(seed); m=len(deltas); stats=[]
            for _ in range(n): stats.append(mean([deltas[rng.randrange(m)] for _ in range(m)]))
            stats.sort(); return mean(deltas), stats[int(0.025*n)], stats[int(0.975*n)]
        m,lo,hi=ci([x-y for x,y in zip(ps['G10'],ps['G0'])])
        rep=r['comparisons']['G10_minus_G0']
        match=abs(m-rep['mean'])<1e-12 and abs(lo-rep['ci95_lo'])<1e-12 and abs(hi-rep['ci95_hi'])<1e-12
        add("recompute_saved_stats","PASS" if match else "FAIL", f"match={match} delta={m}")
    except Exception as e:
        add("recompute_saved_stats","FAIL", str(e))
    elapsed=round(time.perf_counter()-t0,4)
    overall="PASS" if all(c['status']=="PASS" for c in checks) else ("PARTIAL" if any(c['status']=="PASS" for c in checks) else "FAIL")
    out={"overall":overall,"elapsed_seconds":elapsed,"platform":platform.platform(),"python":sys.version.split()[0],"commit":commit,"checks":checks,
         "disclaimer":"Quick integrity/recompute check only. NOT scientific validation, NOT RSI proof, NOT independent external replication."}
    print(json.dumps(out, indent=2))
    return 0 if overall=="PASS" else 1
if __name__=='__main__': raise SystemExit(main())
