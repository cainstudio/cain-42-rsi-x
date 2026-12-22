"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Feasibility descriptive, NOT used to set tau (tau rule committed earlier in 11ea7d6).
Computes D (donor_threshold15.D) on Stage 13 Phase B final process states that had been seen before.
B13_NONE_ADAPT = meta learning from the naive state for 8 generations with no inheritance (closest analogue
to a Stage 15 donor; library on in Stage 13, so the 6 library-off operators are a projection).
B13_NONE_FROZEN = no meta learning (sanity: D must be 0).
Run from the clone root: python3 -I experiments/stage_15_proposal/rev3/stage13_D_feasibility.py ."""
import json, os, sys, statistics
sys.dont_write_bytecode = True  # keep the clone free of __pycache__
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from donor_threshold15 import D
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
B = os.path.join(ROOT, "experiments/stage_13/evidence/main_1fe732d/lineages/phase_b")
def shrink(meta, s=0.65, cap=18.0):  # copy of search12.shrink_meta_for_inheritance for the tables D uses
    f = lambda p: [round(max(1.0, min(cap, 1 + s * (p[0] - 1))), 4), round(max(1.0, min(cap, 1 + s * (p[1] - 1))), 4)]
    return {"op": {o: f(v) for o, v in meta["op"].items()},
            "mode_op": {m: {o: f(v) for o, v in t.items()} for m, t in meta["mode_op"].items()},
            "mode_target": {m: {o: f(v) for o, v in t.items()} for m, t in meta["mode_target"].items()}}
out = {}
for arm in ("B13_NONE_ADAPT", "B13_NONE_FROZEN"):
    raw, shr = [], []
    for rep in sorted(os.listdir(os.path.join(B, arm)), key=lambda r: int(r[3:])):
        meta = json.load(open(os.path.join(B, arm, rep, "FINAL.json")))["meta"]
        raw.append(round(D(meta), 4)); shr.append(round(D(shrink(meta)), 4))
    def summ(v):
        return {"n": len(v), "median": statistics.median(v), "min": min(v), "max": max(v),
                **{f"frac_ge_{t}": round(sum(x >= t for x in v) / len(v), 3) for t in (0.05, 0.10, 0.147, 0.20)}}
    out[arm] = {"transplanted_state_after_shrink": summ(shr), "unshrunk_state": summ(raw)}
print(json.dumps(out, indent=1))
