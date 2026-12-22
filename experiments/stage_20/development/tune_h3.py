"""H3: ordinary tuning of G0 with the task exposure of one training arm. Rule: H3_RULE.md.   tune_h3.py OUT.json"""
import hashlib, json, sys, time; from pathlib import Path
S = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(S / "src"), str(S)]
import lib19 as X, families19 as F, eval19 as V; from lib19 import h64; from meta19 import LB
FACTORS = {"z=1": {"gate_z": 1.}, "z=0.3": {"gate_z": .3}, "z=0": {"gate_z": 0}, "val 400": {"val_n": 400}, "spt1": {"seeds_per_task": 1}, "hard .7": {"hard_frac": .7}, "bank2 vt1": {"bank": 2, "val_top": 1}, "pool1": {"pool_w": 1}, "K48 scr12": {"K": 48, "screen_n": 12},
           "small gens": {"K": 16, "screen_n": 16, "full_n": 32, "refine_top": 4, "val_n": 100, "gate_z": 1}, "const op": {"op_const": 1}, "incparent": {"p_inc_parent": .7}, "vocab m,sd,p": {"feat_u": .2, "feat_B": .2, "feat_n": .2, "feat_sd": 3, "feat_m": 2}}
def fit(genes):
    d = {**X.G0_GENES, **genes}; n = max(1, round(LB / X.gen_cost(X.genome(d))))
    while X.gen_cost(X.genome(d)) * n > LB: d["val_n"] -= 1; assert d["val_n"] >= 40
    return {k: v for k, v in d.items() if v != X.G0_GENES[k]}
def play(tag, genes, per):
    fams = F.dev_families(); G = [X.genome(g) for g in genes.values()]; N = len(fams)
    R = X.run(G, [(fams[i % N], h64("H3", tag, i), LB, 800, i // N % 2, 0, k) for k in range(len(G)) for i in range(per * N)]); m = per * N
    g = {n: [r.final_truth - r.start_truth for r in R[k * m:(k + 1) * m]] for k, n in enumerate(genes)}
    d = {n: [a - b for a, b in zip(x, g["G0"])] for n, x in g.items()}
    s = {n: {"genes": genes[n], "gain": sum(g[n]) / m, "minus_G0": sum(x) / m, "se": (sum((v - sum(x) / m) ** 2 for v in x) / (m - 1) / m) ** .5, "runs_per_generation": X.gen_cost(X.genome(genes[n])), "lineages": m} for n, x in d.items()}
    for n, x in s.items(): print(tag, f"{n:14s} gain {x['gain']:.4f} minus G0 {x['minus_G0']:+.4f} +- {x['se']:.4f}", flush=True)
    return s, g
if __name__ == "__main__":
    fo = open(sys.argv[1], "x"); t = time.time(); one, r1 = play("round1", {"G0": {}, **{n: fit(g) for n, g in FACTORS.items()}}, 24)
    order = sorted((n for n in FACTORS if one[n]["minus_G0"] > 0), key=lambda n: -one[n]["minus_G0"]); pick, names, combos = {}, [], {}
    for n in order:
        if len(names) == 5: break
        if set(FACTORS[n]) & set(pick): continue
        pick = {**pick, **FACTORS[n]}; names.append(n); combos[" + ".join(names)] = fit(pick)
    two, r2 = play("round2", {"G0": {}, "H2": fit(V.HUMAN), **combos}, 30); best = max(two, key=lambda n: two[n]["gain"]); used = sum(x["lineages"] for s in (one, two) for x in s.values()); assert used <= 13200
    json.dump({"rule_sha256": hashlib.sha256((S / "development/H3_RULE.md").read_bytes()).hexdigest(), "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "round1": one, "round2": two, "H3": best, "H3_genes": two[best]["genes"], "lineages": used, "seconds": time.time() - t, "raw_round1": r1, "raw_round2": r2}, fo); print("H3 =", best, two[best]["genes"], "lineages", used)
