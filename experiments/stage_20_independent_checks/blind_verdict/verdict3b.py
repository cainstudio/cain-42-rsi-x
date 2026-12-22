"""Version 2, for the text with "Definitions" (hashes in TEXT2_HASHES).
Third verdict program. Written from PREREGISTRATION.md, STATISTICS.md, SPEC.md, NOVELTY_SPEC.md, CRITERIA.md, prereg.json only.
Status: CODE-BLIND, NOT OUTCOME-BLIND (see STATUS.md). Every reading the text does not settle is a CHOICE_* constant.
usage: verdict3b.py prereg.json rows.jsonl [external.json]
external: booleans limitation, protocol, statistics, recalculation, reexecution, integrity; integer invention_motifs. Absent = false."""
import json, sys, math
import numpy as np
from scipy.stats import t as T

LATER = ["G%d-G%d" % (i + 1, i) for i in range(1, 8)]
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
        rows = []
        for line in open(path):
            o = json.loads(line)
            if isinstance(o, list): rows.append(o); continue
            if "family" not in o: continue
            f = o["family"]["name"]
            if f in s.fam: s.err.append("family twice: " + f)
            s.fam[f] = (o["stratum"], o["family"]["cls"])
        for arm, rep, f, lin, gain in (r[:5] for r in rows):
            if f not in s.fam: s.err.append("row of unknown family " + f); continue
            if (arm in shared) != (rep is None): s.err.append("shared/replicate mismatch " + arm)
            c = s.cell.setdefault((arm, rep, f), {})
            if lin in c: s.err.append("duplicate row")
            if not isinstance(gain, (int, float)) or not math.isfinite(gain): s.err.append("bad gain"); continue
            c[lin] = gain
        s.shared, s.want = shared, set(range(L))
        if any(set(c) != s.want for c in s.cell.values()): s.err.append("incomplete or foreign lineages in a cell")
        for st in pre["strata"]:
            if sum(v[0] == st for v in s.fam.values()) != pre["families_per_stratum"]: s.err.append("family count " + st)
    def mean(s, arm, rep, f):
        c = s.cell.get((arm, None if arm in s.shared else rep, f))
        return None if c is None or set(c) != s.want else sum(c.values()) / len(c)
    def pooled(s, arm, cls, strata):
        return [g for (a, r, f), c in s.cell.items() if a == arm and s.fam[f][1] == cls and s.fam[f][0] in strata for g in c.values()]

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
            sd = {k: np.std(d.pooled("A", k, c["strata"]), ddof=0) for k in {d.fam[f][1] for f in fams}}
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
    grp, later = any(S(x) for x in GROUPS), any(sig(x) for x in LATER)
    strict_later = any(S(x) for x in LATER)
    need, inv = math.ceil(pre["replicates"] / 2), ext.get("invention_motifs", 0)
    Q = ["QUARTER %d" % i for i in range(1, 5)]
    full = {"First-order improvement": g0ci[0] > 0, "Improver improvement": S(*BASE), "Held-out performance": S("P1"),
         "Invention": S("ABL library", "ABL scrambled") and inv >= need,
         "Causal attribution": grp and sig("ABL scrambled"), "Generalization": S("T:T2_size", "T:T3_budget", "T:T4_reward"),
         "Transfer": S("T:T5_far"), "Functional inheritance": grp and later,
         "Second-order improvement": S(*BASE, "P3", "C-FD") and four,
         "Repeated cycle": S("LATE", *LEVEL2) and later, "Sustained compounding": S(*BASE, *LEVEL2, *Q)}
    onesig = any(sig(x) for x in GROUPS)
    part = {"Improver improvement": sig("P1"), "Held-out performance": sig("P1"), "Invention": sig("ABL library") or sig("ABL rule"),
         "Causal attribution": onesig, "Functional inheritance": onesig, "Transfer": sig("T:T5_far"),
         "Generalization": any(sig(x) for x in ("T:T2_size", "T:T3_budget", "T:T4_reward")), "Repeated cycle": sig("LATE") or later}
    v = {k: "SUPPORTED" if quiet and x else "PARTIAL" if quiet and part.get(k) else "NOT SUPPORTED" for k, x in full.items()}
    Y = lambda k: v[k] == "SUPPORTED"
    E = lambda k: ext.get(k) is True
    tr = {1: E("limitation"), 2: Y("Invention"), 3: E("protocol") and quiet and E("statistics"), 4: Y("Improver improvement"),
          5: Y("Generalization") and Y("Transfer"), 6: Y("Functional inheritance"), 7: quiet and S("P2"),
          8: Y("Second-order improvement"), 9: Y("Repeated cycle"), 10: Y("Sustained compounding")}
    ops = all(E(k) for k in ("recalculation", "reexecution", "integrity"))
    label = ("NO VERDICT: ANALYSIS STOPPED" if d.err else "INTERNAL CRITERIA MET, AWAITING EXTERNAL REPLICATION" if ops and all(tr.values())
             else "PARTIALLY CLOSED" if ops and tr[3] and tr[4] and tr[6] and tr[8] else "NOT CLOSED")
    if d.err: v = {k: "NO VERDICT" for k in v}
    p3 = res["P3"]
    return dict(verdicts=v, transitions=tr, label=label, later_generation_reading=dict(any_size=later, at_least_minimum=strict_later), aa_quiet=quiet, g0_mean=g0, g0_ci99=g0ci, four_percent=four,
                scope="beats a hand-set fixed improver" if S("C-FT") else "tuned itself past its own starting point, not past a hand-set fixed improver",
                P3_null_reading=None if S("P3") else "evidence of no effect" if p3["evaluable"] and p3["ci95"][1] < pre["sesoi"] else "not established",
                mechanisms={n: res[n]["supported"] for n in pre["families_of_tests"]["mechanisms"]}, data_errors=sorted(set(d.err)))

if __name__ == "__main__":
    pre = json.load(open(sys.argv[1])); d = Data(sys.argv[2], pre); res = analyse(pre, d)
    ext = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
    json.dump(dict(contrasts=res, **verdicts(pre, d, res, ext)), sys.stdout, indent=1, default=float)
