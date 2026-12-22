"""Third verdict program. Written from PREREGISTRATION.md, STATISTICS.md, SPEC.md, NOVELTY_SPEC.md, CRITERIA.md, prereg.json only.
Status: CODE-BLIND, NOT OUTCOME-BLIND (see STATUS.md). Every reading the text does not settle is a CHOICE_* constant.
usage: verdict3.py prereg.json rows.jsonl [external.json]   external: {"recalculation":bool,"reexecution":bool,"integrity":bool,"invention_motifs":int}"""
import json, sys, math
import numpy as np
from scipy.stats import t as T

CHOICE_SIGNIFICANT = "p_holm<alpha and ci99>0"   # A4: or p_holm<alpha alone
CHOICE_NOFAMILY = "raw p"                        # A6: contrasts in no Holm family; never enter a verdict as SUPPORTED
CHOICE_FD = "SUPPORTED"                          # A5
CHOICE_G0SD = "pooled SD (ddof 1) of arm A lineage gains, all families of the class"  # A7
CHOICE_LATER = ["G%d-G%d" % (i + 1, i) for i in range(1, 8)]  # A8: G1-G0 excluded
CHOICE_MISSING_EXTERNAL = False                  # fail closed
GROUPS = ["ABL " + g for g in ("proposal", "vocab", "alloc", "gate", "rule", "library")]
LEVEL2 = ["TM-T0", "TS-TM", "N4-N0", "N8-N4"]
BASE = ["P1", "P2", "C-H", "C-H2", "C-H3"]

def crossed(D):
    R, F = D.shape; m = D.mean()
    msr = F * ((D.mean(1) - m) ** 2).sum() / (R - 1)
    msf = R * ((D.mean(0) - m) ** 2).sum() / (F - 1)
    e_ = D - D.mean(1, keepdims=True) - D.mean(0, keepdims=True) + m
    mse = (e_ ** 2).sum() / ((R - 1) * (F - 1))
    cr, cf, e = msr / (R * F), msf / (R * F), mse / (R * F)
    V = cr + cf - e
    if V < max(cr, cf):
        V, df = (cr, R - 1) if cr >= cf else (cf, F - 1)
    else:
        den = cr**2 / (R - 1) + cf**2 / (F - 1) + e**2 / ((R - 1) * (F - 1))
        df = V * V / den if den > 0 else F - 1
    if V <= 1e-30:                               # numerically zero variance
        z = abs(m) < 1e-15
        return m, 0.0, df, (m, m), (m, m), .5 if z else float(m < 0)
    se = math.sqrt(V); q95, q99 = T.ppf(.975, df), T.ppf(.995, df)
    return m, se, df, (m - q95 * se, m + q95 * se), (m - q99 * se, m + q99 * se), float(T.sf(m / se, df))

def holm(p):
    out, run, k = {}, 0.0, len(p)
    for i, (n, v) in enumerate(sorted(p.items(), key=lambda x: x[1])):
        run = max(run, min(1.0, (k - i) * v)); out[n] = run
    return out

class Data:
    def __init__(s, path, pre):
        s.fam, s.cell, s.err = {}, {}, []
        shared, L = set(pre["shared_arms"]), pre["lineages_per_cell"]
        for line in open(path):
            o = json.loads(line)
            if "family" not in o: continue
            f = o["family"]["name"]
            if f in s.fam: s.err.append("family twice: " + f)
            s.fam[f] = (o["stratum"], o["family"]["cls"])
            lists = o.get("rows") or [v for v in o.values() if isinstance(v, list) and v and isinstance(v[0], list)][0]
            for r in lists:
                arm, rep, fn, lin, gain = r[:5]
                if fn != f: s.err.append("row under wrong family")
                if (arm in shared) != (rep is None): s.err.append("shared/replicate mismatch " + arm)
                c = s.cell.setdefault((arm, rep, f), {})
                if lin in c: s.err.append("duplicate row")
                if not isinstance(gain, (int, float)) or not math.isfinite(gain): s.err.append("bad gain"); continue
                c[lin] = gain
        s.shared, s.want = shared, set(range(L))
        for st in pre["strata"]:
            if sum(v[0] == st for v in s.fam.values()) != pre["families_per_stratum"]: s.err.append("family count " + st)
    def mean(s, arm, rep, f):
        c = s.cell.get((arm, None if arm in s.shared else rep, f))
        return None if c is None or set(c) != s.want else sum(c.values()) / len(c)
    def pooled(s, arm, cls):
        return [g for (a, r, f), c in s.cell.items() if a == arm and s.fam[f][1] == cls for g in c.values()]

def analyse(pre, d):
    res = {}
    for c in pre["contrasts"]:
        fams = sorted(f for f, (st, cl) in d.fam.items() if st in c["strata"] and c["problem_class"] in (None, cl))
        M = [[(d.mean(c["a"], r, f), d.mean(c["b"], r, f)) for f in fams] for r in range(c["replicates"])]
        r = dict(a=c["a"], b=c["b"], R=c["replicates"], F=len(fams), sesoi=pre["sesoi_far"] if c["unit"] == "G0_sd" else pre["sesoi"])
        if len(fams) < 2 or any(x is None for row in M for y in row for x in y):
            res[c["name"]] = dict(r, evaluable=False, p=1.0); continue
        D = np.array([[x - y for x, y in row] for row in M])
        if c["unit"] == "G0_sd":
            sd = {k: np.std(d.pooled("A", k), ddof=1) for k in {d.fam[f][1] for f in fams}}
            if min(sd.values()) <= 0: res[c["name"]] = dict(r, evaluable=False, p=1.0); continue
            D = D / np.array([sd[d.fam[f][1]] for f in fams])
        m, se, df, c95, c99, p = crossed(D)
        res[c["name"]] = dict(r, evaluable=True, diff=m, se=se, df=df, ci95=c95, ci99=c99, p=p)
    infam = {}
    for fam, names in pre["families_of_tests"].items():
        for n, v in holm({n: res[n]["p"] for n in names}).items(): infam.setdefault(n, []).append(v)
    for n, r in res.items():
        r["in_family"] = n in infam; r["p_holm"] = max(infam[n]) if n in infam else r["p"]
        r["significant"] = bool(r["evaluable"] and r["p_holm"] < pre["alpha"] and r["ci99"][0] > 0)
        r["supported"] = bool(r["significant"] and r["diff"] >= r["sesoi"])
        r["decision"] = ("NOT EVALUABLE" if not r["evaluable"] else "SUPPORTED" if r["supported"]
                         else "SIGNIFICANT, SMALLER THAN MINIMUM" if r["significant"] else "NOT SUPPORTED")
    return res

def verdicts(pre, d, res, ext):
    S = lambda *n: all(res[x]["in_family"] and res[x]["supported"] for x in n)
    sig = lambda n: res[n]["in_family"] and res[n]["significant"]
    aa = res["NULL AA-A"]; quiet = bool(aa["evaluable"] and aa["ci99"][0] <= 0 <= aa["ci99"][1])
    f123 = [f for f, v in d.fam.items() if v[0] in ("T1_near", "T2_size", "T3_budget")]
    g = [d.mean("A", None, f) for f in f123]
    if g and None not in g:
        g0 = float(np.mean(g)); h = T.ppf(.995, len(g) - 1) * np.std(g, ddof=1) / math.sqrt(len(g)); g0ci = (g0 - h, g0 + h)
    else: g0, g0ci = float("nan"), (float("nan"),) * 2
    four = bool(res["P3"]["evaluable"] and res["P3"]["diff"] >= pre["sesoi_relative_P3"] * g0)
    grp, later = any(S(x) for x in GROUPS), any(sig(x) for x in CHOICE_LATER)
    need = math.ceil(pre["replicates"] / 2)
    v = {"First-order improvement": g0ci[0] > 0, "Improver improvement": S(*BASE), "Held-out performance": S("P1"),
         "Invention": S("ABL library", "ABL scrambled") and ext.get("invention_motifs", 0) >= need,
         "Causal attribution": grp and sig("ABL scrambled"), "Generalization": S("T:T2_size", "T:T3_budget", "T:T4_reward"),
         "Transfer": S("T:T5_far"), "Functional inheritance": grp and later,
         "Second-order improvement": S(*BASE, "P3", "C-FD") and four,
         "Repeated cycle": S("LATE", *LEVEL2) and later,
         "Sustained compounding": S(*BASE, *LEVEL2, *["QUARTER %d" % i for i in range(1, 5)])}
    v = {k: bool(x) and quiet and not d.err for k, x in v.items()}
    ops = [bool(ext.get(k, CHOICE_MISSING_EXTERNAL)) for k in ("recalculation", "reexecution", "integrity")]
    part = all(v[k] for k in ("Held-out performance", "Improver improvement", "Functional inheritance", "Second-order improvement"))
    # A1: the ten transitions are not in the text. Strictest reading: every verdict of the table.
    label = ("INTERNAL CRITERIA MET, AWAITING EXTERNAL REPLICATION" if all(ops) and all(v.values())
             else "PARTIALLY CLOSED" if all(ops) and part else "NOT CLOSED")
    p3 = res["P3"]
    return dict(verdicts=v, label=label, aa_quiet=quiet, g0_mean=g0, g0_ci99=g0ci, four_percent=four,
                scope="beats a hand-set fixed improver" if S("C-FT") else "tuned itself past its own starting point, not past a hand-set fixed improver",
                P3_null_reading=None if S("P3") else "evidence of no effect" if p3["evaluable"] and p3["ci95"][1] < pre["sesoi"] else "not established",
                mechanisms={n: res[n]["supported"] for n in pre["families_of_tests"]["mechanisms"]}, data_errors=sorted(set(d.err)))

if __name__ == "__main__":
    pre = json.load(open(sys.argv[1])); d = Data(sys.argv[2], pre); res = analyse(pre, d)
    ext = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
    json.dump(dict(contrasts=res, **verdicts(pre, d, res, ext)), sys.stdout, indent=1, default=float)
