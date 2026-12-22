"""Stage 19 raw-data verifier. Stdlib only; imports nothing from the campaign.
usage: verify_campaign.py PREREG.json ROWS.jsonl TRAIN_LEDGER.jsonl... [--results RESULTS.json] [--ledger final_ledger.jsonl] --out OUT.json
Recomputes from raw rows: design completeness, ledger hash chains, generation lineage, every registered contrast, Holm, decisions,
and the SELF/FROZEN symmetry. A check that cannot run is reported as NOT RUN, never as a pass."""
import argparse, collections, hashlib, itertools, json, math, statistics as st
ap = argparse.ArgumentParser(); [ap.add_argument(x) for x in ("prereg", "rows")]; ap.add_argument("ledgers", nargs="+"); [ap.add_argument(x) for x in ("--results", "--ledger", "--out")]; A = ap.parse_args()
C = json.load(open(A.prereg)); checks = []; sha = lambda b: hashlib.sha256(b).hexdigest()
def ck(name, ok, detail=""): checks.append({"check": name, "status": "NOT RUN" if ok is None else "PASS" if ok else "FAIL", "detail": detail}); print(checks[-1]["status"], name, detail)
def tcdf_upper(t, df):          # Gauss-free: composite Simpson on the angle form of the t density
    k = math.exp(math.lgamma((df+1)/2)-math.lgamma(df/2))/math.sqrt(math.pi); a, b, n = math.atan(abs(t)/math.sqrt(df)), math.pi/2, 600; h = (b-a)/n
    s = sum((1 if i in (0, n) else 4 if i & 1 else 2)*max(0., math.cos(a+i*h))**(df-1) for i in range(n+1))*k*h/3; return s if t >= 0 else 1-s
import functools
@functools.lru_cache(None)
def tq(p, df):
    lo, hi = 0., 64. if df >= 2 else 1e4
    for _ in range(60):
        m = (lo+hi)/2; lo, hi = (m, hi) if tcdf_upper(m, df) > p else (lo, m)
    return hi
# ledgers -----------------------------------------------------------------------------------------------------------
final, gens = {}, collections.defaultdict(list)
def chain(p):
    prev = "GENESIS"; B = []
    for i, l in enumerate(open(p)):
        try: r = json.loads(l); b = r["body"]
        except (ValueError, KeyError): return i, B          # truncated or damaged line
        if b["prev"] != prev or sha(json.dumps(b, sort_keys=True).encode()) != r["hash"]: return i, B
        prev = r["hash"]; B.append(b)
    return None, B
for p in A.ledgers:
    bad, B = chain(p); ck("ledger chain "+p.rsplit("/", 1)[-1], bad is None, f"{len(B)} records" if bad is None else f"broken at line {bad}")
    for b in B:
        if b["type"] == "final": final[b["arm"], b["rep"]] = b
        if b["type"] == "metagen": gens[b["arm"], b["rep"]].append(b)
R = range(C["replicates"]); MECHS = C.get("mechanisms", []); RM = range(C.get("mechanism_replicates", 0)); need_arms = ["SELF", "FROZEN", "NONMETA"]+(["NEXT_SELF", "NEXT_MID", "NEXT_G0"] if any(q["name"] == "N8-N4" for q in C["contrasts"]) else [])+(["TRANS_MID"] if any(q["name"] == "TS-TM" for q in C["contrasts"]) else [])+(["TUNED", "DRIFT", "TRANS_SELF", "TRANS_G0"] if any(q["name"] == "C-FD" for q in C["contrasts"]) else []); miss = [(a, r) for a in need_arms for r in R if (a, r) not in final]+[(a, r) for a in MECHS for r in RM if (a, r) not in final]; ck("all training arms finished", not miss, str(miss) if miss else "")
prints = collections.defaultdict(list)
for (a, r), G in gens.items():
    if a == "SELF": prints[json.dumps([b["candidates"] for b in G], sort_keys=True)].append(r)
clone = [v for v in prints.values() if len(v) > 1]; ck("no replicate is a copy of another", not clone, str(clone) if clone else "")
order = []
for p in A.ledgers:
    B = chain(p)[1]; seq = collections.defaultdict(list)
    for i, b in enumerate(B):
        if b["type"] == "metagen":
            seq[b["arm"]].append(b["gen"]); h = B[i-1]
            if h["type"] != "hypothesis" or (h["arm"], h["gen"]) != (b["arm"], b["gen"]): order.append((p.rsplit("/", 1)[-1], b["arm"], b["gen"]))
    if any(v != list(range(len(v))) for v in seq.values()): order.append((p.rsplit("/", 1)[-1], "cycles out of order"))
ck("each cycle's hypothesis was recorded immediately before its test, cycles in order", not order, str(order[:4]) if order else "")
lineage = {}
for r in R:
    s, z = gens.get(("SELF", r), []), gens.get(("FROZEN", r), []); same = 0; k = ("alloc", "gates", "adopted", "candidates", "hypothesis_weights")
    for x, y in zip(s, z):
        if any(x[q] != y[q] for q in k): break
        same += 1
    first = next((b["gen"] for b in s if b["adopted"] is not None), None); f = final.get(("SELF", r))
    seg = [int(f["path"][i][1] != f["path"][i-1][1]) for i in range(1, 9)] if f else None
    lineage[r] = {"identical_metagenerations": same, "first_adoption": first, "adopted": f and f["adopted"], "snapshot_changed_per_segment": seg, "groups_adopted": [next(g["group"] for g in b["gates"] if g["cand"] == b["adopted"]) for b in s if b["adopted"] is not None]}
    if s and z: ck(f"rep {r}: SELF equals FROZEN until SELF first adopts", same >= (len(s) if first is None else first+1) or same == min(len(s), len(z)), f"identical {same}, first adoption {first}")
    if f:
        u = {b["used"]+0 for b in s}; ck(f"rep {r}: budget and adoption count reconcile", f["used"] <= C["T"] and f["adopted"] == sum(b["adopted"] is not None for b in s) and all(b["used"] <= f["used"] for b in s), f"used {f['used']}/{C['T']}")
# controllers: every arm but SELF must keep one controller; G0's controller must be the same in FROZEN and TRANS_G0; SELF must run the genome it last adopted
hyp = collections.defaultdict(list)
for p in A.ledgers:
    for b in chain(p)[1]:
        if b["type"] == "hypothesis": hyp[b["arm"], b["rep"]].append(b)
odd = [k for k, H in hyp.items() if k[0] not in ("SELF", "NONMETA", *MECHS) and len({h["controller_sha256_16"] for h in H}) != 1]; ck("fixed-controller arms never change controller", not odd, str(odd) if odd else f"{sum(k[0] not in ('SELF', 'NONMETA', *MECHS) for k in hyp)} lineages")
odd = [k for k, H in hyp.items() if k[0] in ("SELF", *MECHS) and any(h["controller_sha256_16"] != h["parent_sha256_16"] for h in H)]; ck("SELF and its mechanism-off variants are always run by their own current genome", not odd, str(odd) if odd else "")
NX = ("NEXT_SELF", "NEXT_MID", "NEXT_G0"); g0 = {hyp[k][0]["parent_sha256_16"] for k in hyp if k[0] not in NX}; odd = [k for k, H in hyp.items() if k[0] in ("FROZEN", "TRANS_G0", "NEXT_G0") and {H[0]["controller_sha256_16"]} != g0]; ck("all arms start from one genome, and FROZEN and TRANS_G0 are controlled by it", len(g0) == 1 and not odd, str(odd) if odd else "")
if "NEXT_SELF" in need_arms:
    h0 = lambda a, r, k: hyp[a, r][0][k+"_sha256_16"] if hyp.get((a, r)) else None
    odd = [r for r in R if len({h0(a, r, "parent") for a in NX}) != 1 or h0("NEXT_MID", r, "parent") != h0("TRANS_MID", r, "controller") or h0("NEXT_MID", r, "controller") != h0("TRANS_MID", r, "controller") or h0("NEXT_SELF", r, "controller") != h0("TRANS_SELF", r, "controller")]; ck("next-improver arms all start from the halfway improver and differ only in controller", not odd, str(odd) if odd else "")
if "TRANS_SELF" in need_arms:
    odd = [r for r in R if hyp.get(("SELF", r)) and hyp.get(("TRANS_SELF", r)) and gens["SELF", r][-1]["adopted"] is None and hyp["TRANS_SELF", r][0]["controller_sha256_16"] != hyp["SELF", r][-1]["parent_sha256_16"]]; ck("the transplanted controller is SELF's final genome", not odd, str(odd) if odd else "checked where SELF's last cycle adopted nothing")
    over = [(k, f["used"]) for k, f in final.items() if "used" in f and f["used"] > C["T"]]; ck("no arm exceeded the lineage budget T", not over, str(over) if over else "")
# provenance of library motifs, NOVELTY_SPEC.md
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from novelty_second import Judge; J = None          # second implementation, no campaign code
motifs = []
for (a, r), f in sorted(final.items()):
    if a == "SELF":
        for w, t in (f["path"][8][1].get("lib", []) if isinstance(f["path"][8][1], dict) else []):
            J = J or Judge(); motifs.append({"rep": r, "motif": t, **J.classify(t)})
inv = {"replicates_with_a_counting_motif": len({x["rep"] for x in motifs if x["counts"]}), "replicates": len(R)}; inv["at_least_half"] = 2*inv["replicates_with_a_counting_motif"] >= len(R)
ops = {f"{a} rep {r}": {k: f.get(k) for k in ("used", "runs", "ops")} for (a, r), f in final.items() if a != "NONMETA"}
# rows --------------------------------------------------------------------------------------------------------------
use = collections.defaultdict(lambda: [0, 0., 0.]); fam, V, own, seen, dup = {}, collections.defaultdict(list), collections.defaultdict(list), set(), 0; shared = set(C["shared_arms"])
broken = 0
for l in open(A.rows):
    try: r = json.loads(l)
    except ValueError: broken += 1; continue
    if isinstance(r, dict): fam[r["family"]["name"]] = (r["stratum"], r["family"]["cls"]); continue
    k = tuple(r[:4]); dup += k in seen; seen.add(k); V[r[0], r[1], r[2]].append(r[4])
    u = use[r[0]]; u[0] += 1; u[1] += r[5]; u[2] += r[6]
    if r[0] == "A": own[r[2]].append(r[4])
ck("every row parses", broken == 0, f"{broken} damaged"); ck("no duplicate rows", dup == 0, f"{len(seen)} rows"); cnt = collections.Counter(s for s, _ in fam.values()); ck("families per stratum", dict(cnt) == {s: C["families_per_stratum"] for s in C["strata"]}, str(dict(cnt)))
arms = {q[x] for q in C["contrasts"] for x in "ab"}; NR = {a: max(q["replicates"] for q in C["contrasts"] if a in (q["a"], q["b"])) for a in arms}; hole = [(a, r, f) for a in arms for r in ([None] if a in shared else range(NR[a])) for f in fam if len(V.get((a, r, f), [])) != C["lineages_per_cell"]]
ck("every registered cell is complete", not hole, f"{len(hole)} incomplete, e.g. {hole[:3]}" if hole else f"{len(arms)} arms")
M = {k: sum(v)/len(v) for k, v in V.items()}; res = {}
for q in C["contrasts"]:
    fs = [f for f, (s, c) in fam.items() if s in q["strata"] and q["problem_class"] in (None, c)]; at = lambda a, r, f: M[a, None if a in shared else r, f]
    if any(h[0] in (q["a"], q["b"]) and h[2] in fs for h in hole) or len(fs) < 2: res[q["name"]] = {"missing": True, "p": 1.}; continue
    sc = {c: st.pstdev([g for f in fs if fam[f][1] == c for g in own[f]]) for c in {fam[f][1] for f in fs}} if q["unit"] == "G0_sd" else None
    D = [[(at(q["a"], r, f)-at(q["b"], r, f))/(sc[fam[f][1]] if sc else 1) for f in fs] for r in range(q["replicates"])]; nr, nf = len(D), len(fs); rm = [st.fmean(x) for x in D]; cm = [st.fmean(x) for x in zip(*D)]; mu = st.fmean(rm)
    # expected-mean-square route: components first, then the variance of the mean
    MR, MF = nf*st.variance(rm), nr*st.variance(cm); SST = sum((x-mu)**2 for y in D for x in y); ME = max(0., SST-MR*(nr-1)-MF*(nf-1))/((nr-1)*(nf-1)); T = MR+MF-ME; top = max(MR, MF)
    df = max(1, T*T/(MR*MR/(nr-1)+MF*MF/(nf-1)+ME*ME/((nr-1)*(nf-1)))) if T > top else (nr-1 if MR >= MF else nf-1); se = math.sqrt(max(T, top)/(nr*nf))
    if se > 0: p = tcdf_upper(mu/se, df); h95, h99 = (tq(x, df)*se for x in (.025, .005))
    else: p = .5 if mu == 0 else float(mu < 0); h95 = h99 = 0.
    res[q["name"]] = {"a": q["a"], "b": q["b"], "mean_b": st.fmean(at(q["b"], r, f) for r in range(q["replicates"]) for f in fs), "diff": mu, "se": se, "df": df, "p": p, "ci95": [mu-h95, mu+h95], "ci99": [mu-h99, mu+h99], "unit": q["unit"], "n_rep": nr, "n_fam": nf, "variance_components": {"rep": (MR-ME)/nf, "fam": (MF-ME)/nr, "cell": ME},
        "replicate_means": rm, "replicates_below_zero": sum(x < 0 for x in rm), "worst_replicate": min(rm), "families_below_zero": sum(x < 0 for x in cm), "worst_family": min(cm)}
first = {}
for s in [*C["strata"], "ALL"]:          # first-order: does unmodified G0 improve solvers over the start programs, families as the unit
    x = [st.fmean(own[f]) for f, (q, _) in fam.items() if s in (q, "ALL") and own[f]]
    if len(x) > 1: m = st.fmean(x); e = st.stdev(x)/math.sqrt(len(x)); h = tq(.005, len(x)-1)*e; first[s] = {"mean_gain_G0": m, "ci99": [m-h, m+h], "families": len(x), "families_not_improved": sum(y <= 0 for y in x)}
for grp, names in C["families_of_tests"].items():
    ps = sorted(((res[n]["p"], i, n) for i, n in enumerate(names))); run = 0.
    for k, (p, _, n) in enumerate(ps):
        run = max(run, min(1., p*(len(ps)-k))); x = res[n]; x["p_holm"] = run; x["family"] = grp
        if x.get("missing"): x["verdict"] = "NOT EVALUABLE"; continue
        need = C["sesoi_far"] if x["unit"] == "G0_sd" else C["sesoi"]; x["verdict"] = ("SUPPORTED" if x["diff"] >= need else "SUPPORTED, BELOW SMALLEST EFFECT OF INTEREST") if run < C["alpha"] and x["ci99"][0] > 0 else "CONTRADICTED" if x["ci99"][1] < 0 else "NOT SUPPORTED"
if A.results:
    Z = json.load(open(A.results))["contrasts"]; d = [] if set(Z) == set(res) else ["registry differs"]
    for n, x in res.items():
        z = Z.get(n, {})
        if "missing" in x: d += [n] if z.get("verdict") != "NOT EVALUABLE" else []; continue
        if "diff" not in z or abs(z["diff"]-x["diff"]) > 1e-9 or abs(z["p_null"]-x["p"]) > 1e-6 or abs(z["ci99"][0]-x["ci99"][0]) > 1e-6 or z.get("verdict") != x.get("verdict") or abs(z.get("p_holm", 0)-x.get("p_holm", 0)) > 1e-5: d.append(n)
    ck("published contrasts, Holm p and verdicts reproduce", not d, f"{len(res)} contrasts" if not d else str(d))
else: ck("published contrasts, Holm p and verdicts reproduce", None, "no results file given")
if A.ledger:
    bad, B = chain(A.ledger); h = next((b for b in B if b["type"] == "rows"), None); ck("final ledger chain and rows hash", bad is None and h is not None and h["sha256"] == sha(open(A.rows, "rb").read()))
else: ck("final ledger chain and rows hash", None, "no final ledger given")
n = collections.Counter(c["status"] for c in checks); print(dict(n))
for k in ("P1", "P2", "P3"):
    x = res.get(k)
    if x and "diff" in x: print(k, x["a"], "-", x["b"], f"{x['diff']:+.5f} CI99 [{x['ci99'][0]:+.5f},{x['ci99'][1]:+.5f}] holm {x['p_holm']:.4g} {x['verdict']}; replicates<0: {x['replicates_below_zero']}/{x['n_rep']}")
if A.out: json.dump({"summary": n, "checks": checks, "contrasts": res, "lineage": lineage, "first_order_G0": first, "motif_provenance": motifs, "invention_flag": inv, "training_compute": ops, "rows": len(seen), "deployment_compute_per_lineage": {a: {"runs": u[1]/u[0], "ops": u[2]/u[0]} for a, u in use.items()}, "inputs": {p: sha(open(p, "rb").read()) for p in [A.prereg, A.rows, *A.ledgers]}}, open(A.out, "w"), indent=1)
raise SystemExit(n["FAIL"] > 0)
