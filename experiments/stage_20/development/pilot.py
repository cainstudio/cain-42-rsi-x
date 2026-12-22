"""Development pilot (exploratory, development families + pseudo-held-out families from a throw-away key). Never used as evidence of advancement.
usage: pilot.py train OUT REP...   |   pilot.py power-train OUT REP... (SELF and FROZEN only)   |   pilot.py power-eval OUT REPS FAMS M (arms A, C, E only)   |   pilot.py eval OUT REPS FAMS M"""
import json, sys, time; from pathlib import Path
S = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(S), str(S / "src")]
from meta19 import *; from families19 import *; from control19 import nonmeta; import eval19 as E, run19
out = Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); t = time.time()
if sys.argv[1].endswith("train"):
    for r in map(int, sys.argv[3:]):
        led = Ledger(out / f"pilot_rep{r}.jsonl", 1e12, {"phase": "development pilot", "rep": r})
        train_replicate(r, 13200, dev_families(), led, "PILOT5", lambda o: print(r, o["arm"], o["metagens"], "adopted", o["adopted"], f"{time.time()-t:.0f}s", diff(X.genome(), X.genome_from(o["path"][-1][1])), flush=True))
        if sys.argv[1] == "power-train": continue
        o = nonmeta(r, 13200, dev_families(), led, "PILOT5"); print(r, X.show(o["solver"][0]), o["dev_score"], f"{time.time()-t:.0f}s", flush=True)
else:
    R, F, m = map(int, sys.argv[3:6]); meta = run19.load_meta([out / f"pilot_rep{r}.jsonl" for r in range(R)]); only = {"A", "C", "E", "FT", "FD", "TS", "T0", "TM", "B", "H", "H2", "H3", "S4"} if sys.argv[1] == "power-eval" else None; only = only if only is None or all(("NONMETA", r) in meta for r in range(R)) else only - {"B"}; [meta.setdefault(("NONMETA", r), {"solver": ["m", "m"]}) for r in range(R)]; led = Ledger(out / f"eval_{int(t)}.jsonl", 1e12, {"phase": "pilot eval"})
    with open(out / "rows.jsonl", "w") as fo:
        for s in (STRATA[:3] if only else STRATA):
            for f in final_families("DEVELOPMENT-PSEUDO-HELDOUT", s, F):
                fo.write(json.dumps({"family": {k: getattr(f, k) for k in X.FAMF + X.FAMD + ["id", "name"]}, "stratum": s}) + "\n")
                for row in E.evaluate(meta, [f], m, led, "DEVELOPMENT-PSEUDO-HELDOUT", only): fo.write(json.dumps(row) + "\n")
                fo.flush(); print(f.name, f"{time.time()-t:.0f}s", flush=True)
