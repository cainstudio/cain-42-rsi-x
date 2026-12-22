"""Held-out evaluation. Families come only from families19.final_families(key); key = sha256(beacon randomness || preregistration sha256)."""
import ctypes as ct, hashlib, json, random, lib19 as X, families19 as F
from lib19 import h64, GI, OPS
from meta19 import LB, MECH, gene_groups, drift
TRUTH_FINAL = 2000
HUMAN = {"gate_z": 1.0, "K": 48, "screen_n": 12, "feat_u": .2, "feat_B": .2, "feat_n": .2, "feat_sd": 3, "feat_m": 2, "hard_frac": .7}
def h3():
    """baseline H3, only from its recorded tuning run; refuses if the record is missing or does not belong to the present rule and script"""
    from pathlib import Path; D = Path(__file__).resolve().parents[1] / "development"; z = json.loads((D / "H3_TUNING.json").read_text()); s = lambda n: hashlib.sha256((D / n).read_bytes()).hexdigest()
    if z["rule_sha256"] != s("H3_RULE.md") or z["script_sha256"] != s("tune_h3.py") or z["H3_genes"] != z["round2"][z["H3"]]["genes"] or (not z["H3_genes"]) != (z["H3"] == "G0"): raise SystemExit("H3 record does not match its rule, script or result")
    return X.genome(z["H3_genes"])
def human2():
    """H with its validation sample trimmed just enough that two generations fit into the lineage budget. H itself costs 12 runs too many per generation, so it gets one generation and leaves half its budget unused"""
    v = 200
    while X.gen_cost(X.genome({**HUMAN, "val_n": v})) > LB / 2: v -= 1
    assert v >= 150; return X.genome({**HUMAN, "val_n": v})
def revert(g, groups):
    """ablation: put the genes of these groups back to their G0 values"""
    c = X.clone(g); G0 = X.genome(); gg = gene_groups()
    for grp in groups:
        for i in range(X.NG):
            if gg[i] == grp: c.g[i] = G0.g[i]
        if grp == "rule": c.rule = G0.rule
        if grp == "library":
            c.nlib = 0; ct.memset(c.lib, 0, ct.sizeof(c.lib)); ct.memset(c.libw, 0, ct.sizeof(c.libw))
            for k in ("op_libleaf", "op_compose", "p_lib"): c.g[GI[k]] = 0
    k = 1.0; full = {q: c.g[GI[q]] for q in ("screen_n", "full_n", "val_n")}; n = max(1, round(LB / X.gen_cost(c)))
    while X.gen_cost(c) * n > LB:          # shrink the three sample sizes by a common factor until the nearest whole number of generations fits. Otherwise a genome slightly over half the budget would lose a whole generation (as baseline H did) and the ablation would measure lost budget. Never dropped, never zero generations
        k *= .98
        for q, v in full.items(): c.g[GI[q]] = max({"screen_n": 2, "full_n": 0, "val_n": 4}[q], v * k)
        assert k > .01
    if k < 1: SHRUNK.append({"groups": groups, "factor": k})
    return c
SHRUNK = []
def scramble(g, seed):
    """same number, sizes and weights of motifs, random content"""
    c = X.clone(g); u = X.genome()
    for i in range(c.nlib): X.L.random_expr(ct.byref(u), h64("scr", seed, i), c.lib[i].len, ct.byref(c.lib[i]))
    return c
def arms(meta):
    """meta: {(arm, rep): final record}. returns [(name, rep|None, genome, budget_multiplier, start program json|None)]"""
    A = [("A", None, X.genome(), 1, None), ("AA", None, X.genome(), 1, None), ("H", None, X.genome(HUMAN), 1, None), ("H2", None, human2(), 1, None), ("H3", None, h3(), 1, None), ("RANDOM", None, X.genome({"p_fresh": 1.0}), 1, None)] + [(f"D{m}", None, X.genome(), m, None) for m in (2, 4, 8)]
    for r in sorted({k[1] for k in meta}):
        S, Z, N = meta["SELF", r], meta["FROZEN", r], meta["NONMETA", r]; C = X.genome_from(S["path"][8][1]); E = X.genome_from(Z["path"][8][1])
        A += [(f"S{i}", r, X.genome_from(S["path"][i][1]), 1, None) for i in range(1, 8)] + [("C", r, C, 1, None), ("E", r, E, 1, None), ("E4", r, X.genome_from(Z["path"][4][1]), 1, None), ("B", r, X.genome(), 1, N["solver"]), ("CB", r, C, 1, N["solver"])]
        A.append(("PLACEBO", r, drift(r, S["adopted"], [X.to_expr(t) for t in S["motifs"]]), 1, None))
        for g in X.GROUPS: A.append((f"C-{g}", r, revert(C, [g]), 1, None))
        if ("TUNED", r) in meta: A += [(n_, r, X.genome_from(meta[m_, r]["path"][8][1]), 1, None) for n_, m_ in (("FT", "TUNED"), ("FD", "DRIFT"), ("TS", "TRANS_SELF"), ("T0", "TRANS_G0"), ("TM", "TRANS_MID"))]
        if ("NEXT_SELF", r) in meta: A += [(n_, r, X.genome_from(meta[m_, r]["path"][8][1]), 1, None) for n_, m_ in (("N8", "NEXT_SELF"), ("N4", "NEXT_MID"), ("N0", "NEXT_G0"))]
        A += [("M-" + k, r, X.genome_from(meta[k, r]["path"][8][1]), 1, None) for k in MECH if (k, r) in meta]
        A += [("Cx4", r, C, 4, None), ("Ex4", r, E, 4, None)]
        A.append(("C-scrambled", r, scramble(C, r), 1, None)); A.append(("Conly-library", r, revert(C, [g for g in X.GROUPS if g != "library"]), 1, None))
    assert all(a[2] is not None and X.gen_cost(a[2]) <= LB for a in A); return A
def arms_record(meta):
    """what each arm is, for the record: genome hash, cost of one generation, and whether an ablated genome had to be shrunk to fit the budget"""
    out = []
    for r in [None] + sorted({k[1] for k in meta}):
        for nm, q, g, b, sp in arms(meta):
            if q != r: continue
            sh = None
            if nm.startswith("C-") and nm[2:] in X.GROUPS: SHRUNK.clear(); revert(X.genome_from(meta["SELF", r]["path"][8][1]), [nm[2:]]); sh = SHRUNK[0]["factor"] if SHRUNK else None
            out.append({"arm": nm, "rep": r, "genome_sha256": hashlib.sha256(bytes(g)).hexdigest(), "budget_multiple": b, "runs_per_generation": X.gen_cost(g), "shrunk_factor": sh, "library": [X.show(t) for _, t in X.genome_json(g)["lib"]], "rule": X.show(X.genome_json(g)["rule"])})
    return out
def evaluate(meta, fams, m, led, key, only=None, progress=None):
    """rows: one per (arm, rep, family, j). All arms share lineage seeds (family, j) except AA, the A/A control."""
    AR = [a for a in arms(meta) if only is None or a[0] in only]; rows = []
    for f in fams:
        jobs, meta_, starts = [], [], []
        for gi, (nm, r, g, b, sp) in enumerate(AR):
            st = None
            if sp is not None: starts.append(X.prog(*sp)); st = 2 + len(starts)
            for j in range(m): jobs.append((f, h64("S20-EVAL", key, f.name, j, "AA" if nm == "AA" else ""), LB * b, TRUTH_FINAL, st if st is not None else j % 2, 0, gi)); meta_.append((nm, r, j))
        led.reserve(sum(j[2] + 2 * TRUTH_FINAL for j in jobs)); R = X.run([a[2] for a in AR], jobs, starts); tkey = {}
        for (nm, r, j), x, jb in zip(meta_, R, jobs):
            base = X.truth(f, h64_truth(jb[1]), TRUTH_FINAL, START[j % 2]) if jb[4] >= 3 else x.start_truth       # gain is always measured from the DEFAULT start program
            rows.append([nm, r, f.name, j, round(x.final_truth - base, 10), x.runs, x.ops, x.retains, x.gens, X.prog_json(x.final), str(jb[1])])
        if progress: progress(f.name)
    return rows
def h64_truth(seed):
    M = (1 << 64) - 1; z = ((seed ^ 0x7247) + 0x9E3779B97F4A7C15) & M; z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M; z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M; return z ^ (z >> 31)
START = [X.Prog(), X.Prog()]
for i in (0, 1): X.L.get_start(i, ct.byref(START[i]))
