"""Independent recalculation. Shares no code with the engine or with analysis19.py/stats19.py.
usage: recalc19.py ROWS.jsonl RESULTS.json [N_RESCORE] [SHARD/SHARDS]
 1. re-scores the final programs of a deterministic sample of rows from scratch (indep19) and compares gains;
 2. recomputes every contrast from the raw rows with a covariance formulation of the crossed variance, numerically integrated t tails,
    and Holm by closed testing; compares with RESULTS.json."""
import hashlib, itertools, json, math, sys; from pathlib import Path
H0 = Path(__file__).resolve().parent; sys.path.insert(0, str(H0)); import indep19 as I
C = json.loads((H0.parent / "prereg.json").read_text()); rows, fam = [], {}
for l in open(sys.argv[1]):
    r = json.loads(l)
    if isinstance(r, dict): fam[r["family"]["name"]] = {**r["family"], "stratum": r["stratum"]}
    else: rows.append(r)
N = int(sys.argv[3]) if len(sys.argv) > 3 else 0; sh, ns = map(int, (sys.argv[4] if len(sys.argv) > 4 else "0/1").split("/")); bad = 0
START = [("m", "m"), (["add", "m", ["sqrt", ["div", ["log", "t"], ["add", "p", 1.0]]]], "m")]
pick = sorted(range(len(rows)), key=lambda i: hashlib.sha256(f"recalc{i}".encode()).digest())[:N][sh::ns]
for i in pick:
    a, rep, f, j, gain, *_, prog, seed = rows[i]; k = I.H(int(seed), 0x7247); n = 2000
    g = I.truth(fam[f], k, n, *prog) - I.truth(fam[f], k, n, *START[j % 2])
    if round(g, 10) != gain: bad += 1; print("GAIN MISMATCH", a, rep, f, j, gain, g)
print(f"re-scored {len(pick)} lineages x 2 programs x 2000 runs from scratch: {bad} mismatches")
if len(sys.argv) > 2 and sh == 0 and sys.argv[2] != "-":
    R = json.loads(Path(sys.argv[2]).read_text()); s = {}; c = {}
    for a, r, f, j, g, *_ in rows: s[a, r, f] = s.get((a, r, f), 0) + g; c[a, r, f] = c.get((a, r, f), 0) + 1
    v = lambda a, r, f: s[a, None if a in C["shared_arms"] else r, f] / c[a, None if a in C["shared_arms"] else r, f]          # KeyError on any missing cell; no fallback
    def tail(t, df):         # t = sqrt(df) tan(u) turns the density into k*cos(u)^(df-1): smooth, integrated by Simpson
        k = math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(math.pi); lo, hi, n = math.atan(t / math.sqrt(df)), math.pi / 2, 6000; h = (hi - lo) / n
        return k * h / 3 * sum((1 if i in (0, n) else 4 if i % 2 else 2) * max(0.0, math.cos(lo + i * h)) ** (df - 1) for i in range(n + 1))
    wrong = 0; P = {}; reps = range(C["replicates"]); REG = {q["name"]: q for q in C["contrasts"]}
    if set(REG) != set(R["contrasts"]): wrong += 1; print("REGISTRY MISMATCH")
    for nm, z in R["contrasts"].items():
        if "missing" in z: continue
        q = REG[nm]; fs = [f for f, x in fam.items() if x["stratum"] in q["strata"] and (q["problem_class"] is None or x["cls"] == q["problem_class"])]; sd = {}
        if [z["a"], z["b"], z["n_fam"], z["n_rep"]] != [q["a"], q["b"], len(fs), len(reps)]: wrong += 1; print("DEFINITION MISMATCH", nm)
        for k in {fam[f]["cls"] for f in fs}: x = [r[4] for r in rows if r[0] == "A" and r[2] in fs and fam[r[2]]["cls"] == k]; m = sum(x) / len(x); sd[k] = math.sqrt(sum((y - m) ** 2 for y in x) / len(x))
        u = (lambda f: sd[fam[f]["cls"]]) if q["unit"] == "G0_sd" else (lambda f: 1.0)
        D = {(r, f): (v(z["a"], r, f) - v(z["b"], r, f)) / u(f) for r in reps for f in fs}; n1, n2 = len(reps), len(fs); mu = sum(D.values()) / n1 / n2
        cr = sum(sum(D[r, f] - mu for f in fs) ** 2 for r in reps) / (n1 * n2) ** 2 * n1 / (n1 - 1); cf = sum(sum(D[r, f] - mu for r in reps) ** 2 for f in fs) / (n1 * n2) ** 2 * n2 / (n2 - 1)      # cluster-sum variances
        rm = {r: sum(D[r, f] for f in fs) / n2 for r in reps}; fm = {f: sum(D[r, f] for r in reps) / n1 for f in fs}; e = sum((D[r, f] - rm[r] - fm[f] + mu) ** 2 for r in reps for f in fs) / ((n1 - 1) * (n2 - 1)) / (n1 * n2)
        V = cr + cf - e; V, df = (V, max(1, V * V / (cr ** 2 / (n1 - 1) + cf ** 2 / (n2 - 1) + e ** 2 / ((n1 - 1) * (n2 - 1))))) if V > max(cr, cf) else (max(cr, cf), n1 - 1 if cr >= cf else n2 - 1)
        p = tail(mu / math.sqrt(V), df) if V > 0 else (0.5 if mu == 0 else float(mu < 0)); P[nm] = p
        if abs(mu - z["diff"]) > 1e-9 or abs(p - z["p_null"]) > 1e-5: wrong += 1; print("CONTRAST MISMATCH", nm, mu, z["diff"], p, z["p_null"])
    for grp, names in C["families_of_tests"].items():
        q = [P.get(n, 1.0) for n in names]; m = len(q)
        for i, n in enumerate(names):
            h = min(1, max(len(T) * min(q[j] for j in T) for k in range(m) for T in ((i,) + x for x in itertools.combinations([j for j in range(m) if j != i], k))))
            if abs(h - R["contrasts"][n]["p_holm"]) > 1e-4: wrong += 1; print("HOLM MISMATCH", n, h, R["contrasts"][n]["p_holm"])
    print(f"recomputed {len(P)} contrasts and Holm by closed testing: {wrong} mismatches"); bad += wrong
sys.exit(bad > 0)
