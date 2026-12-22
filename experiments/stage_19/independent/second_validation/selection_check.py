"""Which controller genes changed in adopted edits, and did they change the meta-level controller? Development ledgers only. usage: selection_check.py LEDGER..."""
import json, sys, collections
CTRL = {"K", "screen_n", "refine_top", "full_n", "val_top", "val_n", "gate_z", "pool_w", "meta_sigma", "meta_rate"}
for p in sys.argv[1:]:
    seen = collections.defaultdict(list); fin = {}
    for l in open(p):
        try: b = json.loads(l)["body"]
        except Exception: print("  damaged or partial line in", p); break
        if b["type"] == "metagen": seen[b["arm"]].append(b)
        if b["type"] == "final" and "path" in b: fin[b["arm"]] = b
    for arm, C in seen.items():
        print(p.split("/")[-1], arm, "cycles", len(C), "complete" if arm in fin else "INCOMPLETE")
        for b in C:
            if b["adopted"] is None: continue
            c = b["candidates"][b["adopted"]]; g = next(x for x in b["gates"] if x["cand"] == b["adopted"]); print(f"   gen {b['gen']} {c['group']:10s} val {g['val']:+.4f} lb {g['lb']:+.4f}", json.dumps(c["diff"])[:260])
        print("   distinct controllers used:", len({json.dumps(b["alloc"], sort_keys=True) for b in C}), "allocations")
