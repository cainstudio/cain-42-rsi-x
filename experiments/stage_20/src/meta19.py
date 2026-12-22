"""Level 2: improving the improver.

One meta-lineage starts from G0 and spends T lineage-evaluations. Each meta-generation proposes K edited genomes,
screens, refines and gates them on fresh development lineages (paired: same family, same seed), and adopts at most one.

The search procedure at this level is read from a CONTROLLER genome, using the same genes that run level 1
(K, screen_n, refine_top, full_n, val_top, val_n, gate_z, pool_w, promotion rule), scaled so that one G0 cycle costs CYCLE lineages
whatever T is; T therefore sets the number of cycles. Edit GENERATION is read from the controller too, in the same form as at level 1:
  op_cross share   a child recombines two earlier candidates that looked better than their parent but were not adopted
  op_macro2 share  a child carries two edits
  grp_* genes      inherited weights over the six limitation hypotheses, multiplied by this lineage's own win rates
  meta_sigma/rate  size and rate of gene edits
  arm SELF   controller = the current improver itself
  arm FROZEN controller = G0 forever
  other arms: a fixed controller passed in (hand-tuned, drift control, transplant test)
The controller genome is the ONLY difference. Both arms learn group weights by the same fixed rule and both draw and store the
same perturbations of meta_sigma / meta_rate; in FROZEN those stored values are never read. Seeds do not depend on the arm, so the
two arms are run-for-run identical until SELF's controller first differs from G0.
"""
import ctypes as ct, hashlib, json, math, statistics as st
import os, sys; sys.path.insert(1, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from novelty19 import counts
import lib19 as X
from lib19 import L, GI, h64

LB = 3296           # level-1 run budget per lineage: two G0 generations (development/BUDGET_RULE.md)
TRUTH_DEV = 800

CYCLE = 824         # lineages per cycle under G0's allocation

def shares(ctrl):
    t = sum(ctrl.g[GI["op_" + o]] for o in X.OPS); return ctrl.g[GI["op_cross"]] / t, ctrl.g[GI["op_macro2"]] / t

def graft(base, cand, parent):
    """apply to `base` the changes that turned `parent` into `cand`"""
    c = X.clone(base)
    for i in range(X.NG):
        if cand.g[i] != parent.g[i]: c.g[i] = cand.g[i]
    if bytes(cand.rule) != bytes(parent.rule): c.rule = cand.rule
    have = [bytes(base.lib[i]) for i in range(base.nlib)]; old = [bytes(parent.lib[i]) for i in range(parent.nlib)]
    for i in range(cand.nlib):
        b = bytes(cand.lib[i])
        if b not in old and b not in have and c.nlib < len(c.lib): c.lib[c.nlib] = cand.lib[i]; c.libw[c.nlib] = cand.libw[i]; c.nlib += 1
    return c if X.gen_cost(c) <= LB and bytes(c) != bytes(base) else None

def alloc(ctrl, T):
    g = lambda k: ctrl.g[GI[k]]
    K = max(2, round(g("K"))); ref = max(1, min(K, round(g("refine_top")))); vt = max(1, min(ref, round(g("val_top"))))
    lam = CYCLE / X.gen_cost(X.genome())          # G0 generation cost -> CYCLE lineages
    while True:
        s = max(2, round(g("screen_n") * lam)); f = max(2, round(g("full_n") * lam)); v = max(4, round(g("val_n") * lam))
        cost = (K + 1) * s + (ref + 1) * f + (vt + 1) * v
        if cost <= max(X.gen_cost(ctrl) * lam * 1.05, 60) or lam < 1e-3: return dict(K=K, scr=s, ref=ref, full=f, vt=vt, val=v, cost=cost)
        if s == 2 and f == 2 and v == 4: K = max(2, K - 1); ref = min(ref, K); vt = min(vt, ref)
        lam *= 0.97

def rank(rule, m, se, df, t, left, sz, stage, key):
    n = len(m); A = ct.c_double * n; o = A()
    L.rank_by_rule(ct.byref(rule), A(*m), A(*se), A(*df), t, left, A(*sz), A(*([0.] * n)), stage, key, n, o)
    return sorted(range(n), key=lambda i: (-o[i], i))

def paired(a, b):
    d = [x - y for x, y in zip(a, b)]; n = len(d); m = sum(d) / n
    return m, (math.sqrt(max(0, sum((x - m) ** 2 for x in d) / (n - 1)) / n) if n > 1 else 1.0), sum(x != 0 for x in d) / n

_N = {}
def novel_pool(pool, k, scan=192, everything=False):
    """the k most frequent harvested motifs (seen at least 3 times, among the `scan` most frequent) that satisfy the frozen novelty rule.
    Without this filter the library filled with copies of code seeded by the author (development pilot 2). Same for SELF and FROZEN."""
    out = []
    for c, m in sorted(((c, m) for m, c in pool.items() if c >= 3), key=lambda z: (-z[0], z[1]))[:scan]:
        if everything:
            out.append((c, m))
            if len(out) == k: break
            continue
        if m not in _N: _N[m] = counts(json.loads(m))
        if _N[m]: out.append((c, m))
        if len(out) == k: break
    return out

class Ledger:
    """append-only, hash-chained; refuses work beyond the authorised run ceiling"""
    def __init__(self, path, max_runs, header):
        self.f = open(path, "x"); self.h = "GENESIS"; self.runs = 0; self.max = max_runs; self.write({"type": "header", **header, "max_runs": max_runs})
    def write(self, rec):
        body = json.dumps({"prev": self.h, **rec}, sort_keys=True); self.h = hashlib.sha256(body.encode()).hexdigest(); self.f.write(json.dumps({"hash": self.h, "body": json.loads(body)}, sort_keys=True) + "\n"); self.f.flush()
    def reserve(self, runs):
        if self.runs + runs > self.max: raise SystemExit(f"DENIED: authorised compute exceeded ({self.runs}+{runs}>{self.max})")
        self.runs += runs

TUNED = {"gate_z": 1.0, "screen_n": 12, "full_n": 32, "val_n": 100}          # hand-tuned fixed controller: half-price cycles and an easier gate (development choice of the author)
def drift(rep, k, motifs):
    """k unselected edits of G0"""
    import random
    g = X.genome(); M = (X.Expr * max(1, len(motifs)))(*motifs); r = random.Random(h64("drift", rep))
    for i in range(k): n = X.Genome(); L.mutate_genome(ct.byref(g), h64("drift", rep, i), r.randrange(6 if motifs else 5), .5, .3, M, len(motifs), LB, ct.byref(n)); g = n
    return g
def train_replicate(rep, T, fams, led, salt, report=lambda *a: None, mechanisms=False):
    """all meta-lineages of one replicate, equal T each. mechanisms: also the arms with one mechanism of SELF switched off"""
    O = {}
    def go(arm, sl=salt, c=None, start=None): O[arm] = meta_lineage(arm, rep, T, fams, led, sl, controller=c, start=start); report(O[arm])
    go("SELF"); go("FROZEN"); S = X.genome_from(O["SELF"]["path"][8][1]); go("TUNED", c=X.genome(TUNED)); go("DRIFT", c=drift(rep, O["SELF"]["adopted"], [X.to_expr(t) for t in O["SELF"]["motifs"]]))
    go("TRANS_SELF", salt + "-TRANSPLANT", S); go("TRANS_G0", salt + "-TRANSPLANT", X.genome())
    HALF = X.genome_from(O["SELF"]["path"][4][1]); go("TRANS_MID", salt + "-TRANSPLANT", HALF)
    go("NEXT_SELF", salt + "-NEXT", S, HALF); go("NEXT_MID", salt + "-NEXT", HALF, HALF); go("NEXT_G0", salt + "-NEXT", X.genome(), HALF)          # the target is an already evolved improver: who makes the better NEXT improver from it
    for k in MECH if mechanisms else (): O[k] = meta_lineage(k, rep, T, fams, led, salt, off=k); report(O[k])
    return O

MECH = {"noCross": "no recombined edits", "noDouble": "no two-part edits", "noLearn": "no learned win rates over the six hypotheses", "noInherit": "hypothesis weights are not inherited: always redrawn from G0's values (step size and rate still are)", "noLibrary": "no motif harvesting, no library", "noFilter": "library fed with the most frequent motifs, without the author's novelty filter", "noLineage": "every cycle starts from G0 again; the best single adopted edit is kept", "noneOfFour": "noCross, noDouble, noLearn and noInherit together"}
PARTS = {**{k: {k} for k in ("noCross", "noDouble", "noLearn", "noInherit", "noLibrary", "noFilter", "noLineage")}, "noneOfFour": {"noCross", "noDouble", "noLearn", "noInherit"}}
def meta_lineage(arm, rep, T, fams, led, salt, log=None, controller=None, off=None, start=None):
    """controller: fixed genome for the transplant test; otherwise SELF uses the incumbent and FROZEN uses G0. off: one mechanism of SELF switched off (MECH)"""; cut = PARTS[off] if off else set(); best_ever = 0.0; top = None
    G0 = X.genome(); inc = X.clone(start or G0); used = 0; gen = 0; path = [(0, X.genome_json(inc))]; nx = 1
    wins = [1.0] * 6; trials = [2.0] * 6; pool = {}; bank = []; adopted = 0; ops = runs = 0.0
    def ev(gs, stage, n):
        """evaluate genomes on the same n fresh (family, seed) lineages; returns gains per genome"""
        nonlocal used, ops, runs
        o0 = h64(salt, rep, gen, stage) % len(fams)
        jobs = [(fams[(o0 + i) % len(fams)], h64(salt, rep, gen, stage, i), LB, TRUTH_DEV, i // len(fams) % 2, 0, k) for k in range(len(gs)) for i in range(n)]
        led.reserve(len(jobs) * (LB + TRUTH_DEV)); R = X.run(gs, jobs); used += len(jobs)
        for r in R:
            ops += r.ops; runs += r.runs
            if r.final_truth - r.start_truth > 0.03:
                buf = (X.Expr * 16)()
                for j in range(L.harvest(ct.byref(r.final), buf, 16)):
                    k = json.dumps(X.from_expr(buf[j])); pool[k] = pool.get(k, 0) + 1
        return [[R[k * n + i].final_truth - R[k * n + i].start_truth for i in range(n)] for k in range(len(gs))]
    while True:
        ctrl = controller if controller is not None else inc if arm == "SELF" or off else G0; a = alloc(ctrl, T)
        if used + a["cost"] > T: break
        ck = lambda k: ctrl.g[GI[k]]
        pc, pm = shares(ctrl); pc, pm = (0.0 if "noCross" in cut else pc), (0.0 if "noDouble" in cut else pm); wr = [1.0] * 6 if "noLearn" in cut else [wins[i] / trials[i] for i in range(6)]; gw = [(G0 if "noInherit" in cut else ctrl).g[GI["grp_" + X.GROUPS[i]]] * wr[i] for i in range(6)]
        led.write({"type": "hypothesis", "arm": arm, "rep": rep, "gen": gen, "used": used, "limitation_ranking": sorted(zip(X.GROUPS, gw), key=lambda z: -z[1]), "evidence": {g: [wins[i], trials[i]] for i, g in enumerate(X.GROUPS)},
                   "controller_sha256_16": hashlib.sha256(bytes(ctrl)).hexdigest()[:16], "parent_sha256_16": hashlib.sha256(bytes(inc)).hexdigest()[:16], "alloc": a})          # written before any candidate of this cycle is evaluated
        mot = [] if "noLibrary" in cut else novel_pool(pool, 48, everything="noFilter" in cut); M = (X.Expr * max(1, len(mot)))(*[X.to_expr(json.loads(k)) for _, k in mot])
        import random; r = random.Random(h64(salt, "prop", rep, gen)); C = []
        for i in range(a["K"]):
            # the child's own step size, rate and group weights are drawn from the controller's FIRST and then used to make the child, so that values
            # which produce good edits are inherited together with those edits. Under a fixed controller the draws always start from that controller.
            own = {"meta_sigma": min(1.5, max(.1, ck("meta_sigma") * 2 ** (.4 * r.gauss(0, 1)))), "meta_rate": min(.9, max(.05, ck("meta_rate") * 2 ** (.4 * r.gauss(0, 1)))), **{"grp_" + q: min(10., max(.05, (G0.g[GI["grp_" + q]] if "noInherit" in cut else ck("grp_" + q)) * 2 ** (.3 * r.gauss(0, 1)))) for q in X.GROUPS}}; own = {k: round(v, 4) for k, v in own.items()}
            gwc = [own["grp_" + q] * wr[j] for j, q in enumerate(X.GROUPS)]; grp = r.choices(range(6), gwc)[0]
            if grp == 5 and not mot and not inc.nlib: grp = r.choice(range(5))
            c = X.Genome(); L.mutate_genome(ct.byref(inc), h64(salt, "mut", rep, gen, i), grp, own["meta_sigma"], own["meta_rate"], M, len(mot), LB, ct.byref(c)); kind = "single"; gs = {grp}; v = r.random()
            if v < pc and len(bank) >= 2:
                (g1, c1, p1), (g2, c2, p2) = r.sample(bank, 2); x = graft(inc, c1, p1); x = x and graft(x, c2, p2)
                if x: c, grp, kind, gs = x, g1, "cross", {g1, g2}
            elif pc <= v < pc + pm:
                g2 = r.choices(range(5 if not mot and not c.nlib else 6), gwc[:5] if not mot and not c.nlib else gwc)[0]; x = X.Genome(); L.mutate_genome(ct.byref(c), h64(salt, "mut2", rep, gen, i), g2, own["meta_sigma"], own["meta_rate"], M, len(mot), LB, ct.byref(x)); c, kind, gs = x, "double", {grp, g2}
            for k_, v_ in own.items(): c.g[GI[k_]] = v_
            C.append((grp, c, kind, gs))
        s = ev([inc] + [c for _, c, *_ in C], "screen", a["scr"]); S = [paired(x, s[0]) for x in s[1:]]; sz = [c.nlib + c.rule.len for _, c, *_ in C]; left = 1 - used / T
        o = rank(ctrl.rule, *map(list, zip(*S)), gen + 1, left, sz, 0, h64(salt, "rk", rep, gen))[:a["ref"]]
        f = ev([inc] + [C[i][1] for i in o], "full", a["full"]); Fs = [paired(x, f[0]) for x in f[1:]]
        for i, q in zip(o, Fs):
            for g in C[i][3]: trials[g] += 1; wins[g] += q[0] > 0          # a two-part edit counts for both of its groups
        for i, q in zip(o, Fs):
            if q[0] > 0 and C[i][2] != "cross": bank.append((C[i][0], X.clone(C[i][1]), X.clone(inc)))
        bank = bank[-16:]
        o2 = rank(ctrl.rule, *map(list, zip(*Fs)), gen + 1, left, [sz[i] for i in o], 1, h64(salt, "rk2", rep, gen))[:a["vt"]]
        v = ev([inc] + [C[o[j]][1] for j in o2], "val", a["val"]); best, win, gates = 0.0, None, []
        w = ck("pool_w") if ck("pool_w") >= .05 else 0
        for j, x in zip(o2, v[1:]):
            d = [p - q for p, q in zip(x, v[0])]; e = [p - q for p, q in zip(f[1 + j], f[0])]
            N = len(d) + w * len(e); mu = (sum(d) + w * sum(e)) / N; var = max(0., (sum(z * z for z in d) + w * sum(z * z for z in e)) - N * mu * mu) / max(1, N - 1)
            lb = mu - ck("gate_z") * math.sqrt(var / N); gates.append({"cand": o[j], "group": X.GROUPS[C[o[j]][0]], "refine": Fs[j][0], "val": sum(d) / len(d), "lb": lb})
            if lb > best: best, win = lb, o[j]
        led.write({"type": "metagen", "arm": arm, "rep": rep, "gen": gen, "used": used, "alloc": a, "hypothesis_weights": gw, "inc_gain": sum(v[0]) / len(v[0]), "gates": gates, "adopted": win,
                   "candidates": [{"group": X.GROUPS[g], "groups": sorted(X.GROUPS[z] for z in gs), "kind": kd, "screen": S[i][0], "refine": Fs[o.index(i)][0] if i in o else None, "genome": hashlib.sha256(bytes(c)).hexdigest()[:16], "diff": diff(inc, c)} for i, (g, c, kd, gs) in enumerate(C)]})
        if win is not None and "noLineage" in cut:
            adopted += 1
            if best > best_ever: best_ever, top = best, X.clone(C[win][1])
        elif win is not None: inc = X.clone(C[win][1]); adopted += 1; bank = [z for z in bank if bytes(z[1]) != bytes(inc)]
        gen += 1
        while nx <= 8 and used >= nx * T / 8 - a["cost"] / 2: path.append((used, X.genome_json(top or inc))); nx += 1
        if log: print(f"{arm} r{rep} g{gen} used {used} inc {sum(v[0])/len(v[0]):.4f} " + ("ADOPT " + gates[[g['cand'] for g in gates].index(win)]["group"] + f" {[g['val'] for g in gates if g['cand']==win][0]:+.4f}" if win is not None else "-"), flush=True)
    while len(path) < 9: path.append((used, X.genome_json(top or inc)))
    path[8] = (used, X.genome_json(top or inc))          # arm C is always the last adopted improver, even if a cheap last cycle ended after the eighth snapshot
    mot = [json.loads(k) for _, k in novel_pool(pool, 48, everything="noFilter" in cut)]
    out = {"motifs": mot, "arm": arm, "rep": rep, "T": T, "used": used, "metagens": gen, "adopted": adopted, "runs": runs, "ops": ops, "path": path}
    led.write({"type": "final", **out}); return out

def gene_groups():
    return [None if (x := L.gene_group_of(i)) < 0 else X.GROUPS[x] for i in range(X.NG)]

def diff(a, b):
    A, B = X.genome_json(a), X.genome_json(b); d = {k: [A["genes"][k], B["genes"][k]] for k in A["genes"] if A["genes"][k] != B["genes"][k]}
    if A["rule"] != B["rule"]: d["rule"] = X.show(B["rule"])
    if A["lib"] != B["lib"]: d["lib"] = [[w, X.show(t)] for w, t in B["lib"]]
    return d
