import copy, hashlib, json, math, random, subprocess, sys, time
from pathlib import Path

S11 = Path("/root/stage12/repo/experiments/stage_11/src")
sys.path.insert(0, str(S11))
import core11 as C, search11 as S

# --- Behavioral signature on synthetic probe states (ZERO task leakage!) ---
def _make_probe_envs():
    rng = random.Random(20261221)
    envs = []
    for B, n in [(16, 8), (32, 8), (20, 8)]:
        for t in (1, B // 2, B - 1):
            pulls = [rng.randint(0, max(1, t // 2)) for _ in range(n)]
            wins = [float(rng.randint(0, p)) for p in pulls]
            m = [(wins[i] + 1.0) / (pulls[i] + 2.0) for i in range(n)]
            sd = [math.sqrt(m[i] * (1.0 - m[i]) / (pulls[i] + 1.0)) for i in range(n)]
            u = [rng.random() for _ in range(n)]
            ts = [rng.betavariate(wins[i] + 1.0, pulls[i] - wins[i] + 1.0) for i in range(n)]
            envs.append((n, {"m": m, "p": [float(x) for x in pulls], "w": wins, "t": [float(t)] * n,
                             "r": [float(B - t)] * n, "B": [float(B)] * n, "n": [float(n)] * n,
                             "u": u, "sd": sd, "ts": ts}))
    return envs

PROBE_ENVS = _make_probe_envs()

def behavior_sig(prog):
    lib = prog.get("lib_used", {})
    sig = []
    for n, env in PROBE_ENVS:
        sv = C.evalx(prog["S"], env, lib, n)
        fv = C.evalx(prog["F"], env, lib, n)
        s_ord = max(range(n), key=lambda j: sv[j])
        f_ord = max(range(n), key=lambda j: (fv[j], env["p"][j]))
        sig.append((s_ord, f_ord))
    return tuple(sig)

def expr_is_arm_varying(expr, lib):
    for n, env in PROBE_ENVS[:4]:
        vals = C.evalx(expr, env, lib, n)
        if max(vals) - min(vals) > 1e-9:
            return True
    return False

def primitive_is_functional(prog, prim_name):
    """Causal ablation on synthetic probes: does replacing prim_name with 0.0 change argmax?"""
    if prim_name not in prog.get("lib_used", {}):
        return False
    base = behavior_sig(prog)
    p2 = copy.deepcopy(prog)
    p2["lib_used"][prim_name] = ("c", 0.0)
    return behavior_sig(p2) != base

# --- Richer multi-dimensional weakness discovery ---
WEAKNESS_MODES = ("coverage_starvation", "over_exploration", "ident_error", "high_noise_regret")

def rich_profile(rows):
    by = {}
    for dom, uid, s, v, d in rows:
        b = by.setdefault(dom, {"n": 0, "regret": 0.0, "cov": 0, "idf": 0, "dist": 0.0, "used": 0.0})
        b["n"] += 1
        b["regret"] += 1.0 - v
        b["cov"] += int(d["coverage_fail"])
        b["idf"] += int(d["ident_fail"])
        b["dist"] += d["distinct"]
        b["used"] += d["used"]
    out = {}
    for dom, b in sorted(by.items()):
        n = b["n"]
        cov = b["cov"] / n
        idf = b["idf"] / n
        cond_id = idf / max(1e-9, 1.0 - cov) if cov < 0.99 else 0.0
        dist_ratio = b["dist"] / max(1.0, b["used"])
        out[dom] = {
            "mean_regret": b["regret"] / n,
            "coverage_fail_rate": cov,
            "ident_fail_rate": idf,
            "cond_ident_fail_rate": cond_id,
            "distinct_per_budget": dist_ratio,
            "n": n,
        }
    return out

def diagnose_weakness(prof, prev_weaknesses=()):
    # Rank domains by regret; allow shifting focus if stuck on same weakness
    doms = sorted(prof.keys(), key=lambda d: -prof[d]["mean_regret"])
    weak = doms[0]
    w = prof[weak]
    # Distinguish genuinely different algorithmic failure modes:
    if w["distinct_per_budget"] < 0.48 and w["coverage_fail_rate"] > 0.35:
        mode = "coverage_starvation"
        default_target = "S"
    elif w["distinct_per_budget"] > 0.72 and w["cond_ident_fail_rate"] > 0.35:
        mode = "over_exploration"
        default_target = "S"
    elif w["cond_ident_fail_rate"] > 0.25 and w["ident_fail_rate"] >= 0.12:
        mode = "ident_error"
        default_target = "F" if w["coverage_fail_rate"] < 0.25 else "S"
    else:
        mode = "high_noise_regret"
        default_target = "S"
    return {"weak_domain": weak, "failure_mode": mode, "default_target": default_target,
            "key": f"{weak}/{mode}", "regret": w["mean_regret"],
            "distinct_per_budget": w["distinct_per_budget"], "cond_ident_fail": w["cond_ident_fail_rate"]}

# --- Process memory (second-order learner) ---
MUT_OPS = ["point", "subtree", "grow", "hoist", "cross", "libleaf", "macro2"]
TARGETS = ["S", "F"]
ALL_FEATS = list(C.FEATURES)
ALL_BIN = list(C.BINARY)

def new_meta():
    return {
        "op": {o: [1.0, 1.0] for o in MUT_OPS},
        "target": {t: [1.0, 1.0] for t in TARGETS},
        "feat": {f: [1.0, 1.0] for f in ALL_FEATS},
        "binop": {o: [1.0, 1.0] for o in ALL_BIN},
        "mode_op": {m: {o: [1.0, 1.0] for o in MUT_OPS} for m in WEAKNESS_MODES},
        "stagnation": 0,
        "process_updates": 0,
        "process_weaknesses_detected": [],
    }

def sample_beta_choice(rng, table, temp=1.0):
    # Thompson sampling with Beta(a, b)
    if temp != 1.0:
        return max(sorted(table), key=lambda k: rng.betavariate(1.0 + (table[k][0]-1.0)/temp, 1.0 + (table[k][1]-1.0)/temp))
    return max(sorted(table), key=lambda k: rng.betavariate(table[k][0], table[k][1]))

def weighted_feat(rng, meta, use_meta):
    if not use_meta:
        return rng.choice(ALL_FEATS)
    # sample proportional to Beta posterior mean^2
    ws = [(f, (meta["feat"][f][0] / (meta["feat"][f][0] + meta["feat"][f][1])) ** 2) for f in ALL_FEATS]
    tot = sum(w for _, w in ws)
    x = rng.random() * tot
    acc = 0.0
    for f, w in ws:
        acc += w
        if x <= acc:
            return f
    return ws[-1][0]

def rand_leaf12(rng, lib, meta, use_meta):
    x = rng.random()
    if lib and x < 0.22:
        return ("L", rng.choice(sorted(lib)))
    if x < 0.36:
        return ("c", round(rng.choice([rng.uniform(0.05, 2.0), rng.uniform(0.05, 0.5), rng.choice([0.25, 0.5, 1.0, 2.0])]), 4))
    return ("f", weighted_feat(rng, meta, use_meta))

def rand_tree12(rng, d, lib, meta, use_meta):
    if d <= 1 or rng.random() < 0.32:
        return rand_leaf12(rng, lib, meta, use_meta)
    if rng.random() < 0.65:
        op = sample_beta_choice(rng, meta["binop"]) if use_meta else rng.choice(ALL_BIN)
    else:
        op = rng.choice(C.UNARY + C.TERNARY)
    return tuple([op] + [rand_tree12(rng, d - 1, lib, meta, use_meta) for _ in range(C.ARITY[op])])

def mutate_one(e, rng, lib, donors, op, meta, use_meta):
    ps = list(S.paths(e))
    p = rng.choice(ps)
    node = S.get(e, p)
    if op == "point":
        if node[0] == "c":
            v = node[1] * (2 ** rng.gauss(0, 0.7)) if node[1] else rng.uniform(0.05, 1.0)
            new = ("c", round(v, 4))
        elif node[0] == "f":
            new = rand_leaf12(rng, {}, meta, use_meta)
        elif node[0] == "L":
            new = ("L", rng.choice(sorted(lib))) if lib else rand_leaf12(rng, {}, meta, use_meta)
        else:
            same = [o for o in C.OPS if C.ARITY[o] == C.ARITY[node[0]]]
            new = tuple([rng.choice(same)] + list(node[1:]))
    elif op == "subtree":
        new = rand_tree12(rng, rng.randint(1, 3), lib, meta, use_meta)
    elif op == "grow":
        o = sample_beta_choice(rng, meta["binop"]) if use_meta else rng.choice(ALL_BIN)
        other = rand_tree12(rng, 2, lib, meta, use_meta)
        new = (o, node, other) if rng.random() < 0.5 else (o, other, node)
    elif op == "hoist":
        new = rng.choice(node[1:]) if node[0] not in ("c", "f", "L") else rand_leaf12(rng, lib, meta, use_meta)
    elif op == "cross" and donors:
        d = rng.choice(donors)
        new = S.get(d, rng.choice(list(S.paths(d))))
    elif op == "libleaf":
        new = ("L", rng.choice(sorted(lib))) if lib else rand_tree12(rng, 2, lib, meta, use_meta)
    elif op == "macro2":
        e1, ok1 = mutate_one(e, rng, lib, donors, rng.choice(["grow", "subtree", "point"]), meta, use_meta)
        if not ok1:
            return e, False
        return mutate_one(e1, rng, lib, donors, rng.choice(["grow", "point", "hoist"]), meta, use_meta)
    else:
        new = rand_tree12(rng, 2, lib, meta, use_meta)
    out = S.put(e, p, new)
    if C.size(out) > C.MAX_NODES or C.depth(out) > C.MAX_DEPTH:
        return e, False
    return out, True

def extract_feats_and_binops(e, lib):
    feats, bops = set(), set()
    stack = [e]
    seen_l = set()
    while stack:
        x = stack.pop()
        if x[0] == "f":
            feats.add(x[1])
        elif x[0] == "L" and x[1] in lib and x[1] not in seen_l:
            seen_l.add(x[1]); stack.append(lib[x[1]])
        elif x[0] != "c":
            if x[0] in ALL_BIN:
                bops.add(x[0])
            stack.extend(x[1:])
    return feats, bops

def clustered_lb(a, b, n_seeds, alpha, n_boot, seed):
    d = [y - x for x, y in zip(a, b)]
    per = [sum(d[i * n_seeds:(i + 1) * n_seeds]) / n_seeds for i in range(len(d) // n_seeds)]
    r = random.Random(seed); m = len(per)
    boots = sorted(sum(per[r.randrange(m)] for _ in range(m)) / m for _ in range(n_boot))
    return boots[int(alpha * n_boot)], sum(per) / m

def multi_suite(salt, split, domains, budgets, per_domain):
    tasks = []
    for b in budgets:
        for d in domains:
            for i in range(per_domain):
                tasks.append(C.make_task(d, f"{salt}|B{b}", split, i, b))
    return tasks

def run_pilot_lineage(seed_prog_name, domains, budgets, G, use_meta, use_lib, start_meta=None, start_lib=None, salt_tag="P0"):
    inc = copy.deepcopy(C.SEED_PROGRAMS[seed_prog_name])
    elites = [dict(inc, _fit=0.0)]
    lib = copy.deepcopy(start_lib) if start_lib else {}
    meta = copy.deepcopy(start_meta) if start_meta else new_meta()
    retains = 0
    weaknesses = []
    hist = []
    total_runs = 0
    for g in range(G):
        rng = random.Random(C._seed_int("pilot12", salt_tag, g))
        dev_screen = multi_suite(f"S12-PILOT|{salt_tag}|g{g}", "dev", domains, budgets, 4)   # 4/dom/B
        dev_full = multi_suite(f"S12-PILOT|{salt_tag}|g{g}", "dev", domains, budgets, 10)    # 10/dom/B
        val = multi_suite(f"S12-PILOT|{salt_tag}|g{g}", "val", domains, budgets, 25)         # 25/dom/B (150 tasks for 3x2!)
        inc_sc = C.evaluate(inc, dev_screen, [0, 1], with_diag=True)
        total_runs += inc_sc["n_runs"]
        prof = rich_profile(inc_sc["rows"])
        wk = diagnose_weakness(prof, weaknesses)
        mode = wk["failure_mode"]

        donors = [e["S"] for e in elites] + [e["F"] for e in elites]
        inc_sig = behavior_sig(inc)
        seen_ids, seen_sigs = {inc["id"]}, {inc_sig}
        cands, tries = [], 0
        # If stagnating and adaptive meta, raise exploration temperature
        temp = 1.0 + 0.5 * min(3, meta["stagnation"]) if use_meta else 1.0
        while len(cands) < 36 and tries < 800:
            tries += 1
            parent = max(rng.sample(elites, min(3, len(elites))), key=lambda e: e.get("_fit", 0.0)) if elites else inc
            if use_meta:
                op = sample_beta_choice(rng, meta["mode_op"][mode], temp) if rng.random() < 0.7 else sample_beta_choice(rng, meta["op"], temp)
                target = sample_beta_choice(rng, meta["target"], temp)
            else:
                op = rng.choice(MUT_OPS[:6])
                target = wk["default_target"] if rng.random() < 0.8 else ("F" if wk["default_target"] == "S" else "S")
            Sx, Fx = parent["S"], parent["F"]
            if target == "S":
                Sx, ok = mutate_one(Sx, rng, lib if use_lib else {}, donors, op, meta, use_meta)
            else:
                Fx, ok = mutate_one(Fx, rng, lib if use_lib else {}, donors, op, meta, use_meta)
            if not ok:
                continue
            p = S.make_prog(Sx, Fx, lib, f"{target}:{op}", parent["id"])
            if p["id"] in seen_ids:
                continue
            sig = behavior_sig(p)
            if sig in seen_sigs:
                continue
            seen_ids.add(p["id"]); seen_sigs.add(sig)
            p["_op"], p["_target"] = op, target
            cands.append(p)

        for p in cands:
            ev = C.evaluate(p, dev_screen, [0, 1])
            total_runs += ev["n_runs"]
            p["_screen"] = ev["mean"]
        top_r = sorted(cands, key=lambda p: -p["_screen"])[:8]
        inc_dev = C.evaluate(inc, dev_full, [0, 1, 2])
        total_runs += inc_dev["n_runs"]
        inc["_fit"] = inc_dev["mean"]
        for p in top_r:
            ev = C.evaluate(p, dev_full, [0, 1, 2])
            total_runs += ev["n_runs"]
            p["_fit"] = ev["mean"]
        for p in cands:
            p.setdefault("_fit", p["_screen"] - inc_sc["mean"] + inc_dev["mean"] - 1.0)

        finalists = sorted(top_r, key=lambda p: -p["_fit"])[:2]
        vi = C.evaluate(inc, val, [0, 1, 2])
        total_runs += vi["n_runs"]
        retained = None
        best_lb, best_md = -1.0, 0.0
        for p in finalists:
            vb = C.evaluate(p, val, [0, 1, 2])
            total_runs += vb["n_runs"]
            lb, md = clustered_lb(vi["scores"], vb["scores"], 3, 0.05 / len(finalists), 1000, C._seed_int("p12g", salt_tag, g, p["id"]))
            if lb > best_lb:
                best_lb, best_md = lb, md
            if lb > 0 and retained is None:
                retained = p

        # Meta update (both dev-refinement and validated-retain signal!)
        if use_meta:
            inc_f, inc_b = extract_feats_and_binops(inc["S"], lib)
            for p in top_r:
                win = p["_fit"] > inc["_fit"]
                idx = 0 if win else 1
                meta["op"][p["_op"]][idx] += 1.0
                meta["mode_op"][mode][p["_op"]][idx] += 1.0
                meta["target"][p["_target"]][idx] += 1.0
                pf, pb = extract_feats_and_binops(p["S"], lib)
                for f in pf:
                    meta["feat"][f][idx] += 0.5
                for b in pb:
                    meta["binop"][b][idx] += 0.5
            if retained is not None:
                # strong credit for validated retains!
                meta["op"][retained["_op"]][0] += 3.0
                meta["mode_op"][mode][retained["_op"]][0] += 3.0
                meta["target"][retained["_target"]][0] += 3.0
                pf, pb = extract_feats_and_binops(retained["S"], lib)
                for f in pf:
                    meta["feat"][f][0] += 2.0
                for b in pb:
                    meta["binop"][b][0] += 2.0
                meta["stagnation"] = 0
            else:
                meta["stagnation"] += 1
            meta["process_updates"] += 1

        if retained is not None:
            retains += 1
            weaknesses.append(wk["key"])
            inc = retained

        # Elites + intron-filtered library learning
        pool = {p["id"]: p for p in cands}; pool[inc["id"]] = inc
        ranked = sorted(pool.values(), key=lambda p: -p["_fit"])
        elites = ranked[:8]
        if inc["id"] not in {e["id"] for e in elites}:
            elites = [inc] + elites[:-1]
        if use_lib:
            counts = {}
            for p in ranked[:6]:
                subs = set()
                for e in (p["S"], p["F"]):
                    for pa in S.paths(e):
                        s_ = S.get(e, pa)
                        if 3 <= C.size(s_) <= 9 and expr_is_arm_varying(s_, lib):
                            subs.add(json.dumps(C.canon(s_)))
                for s_ in subs:
                    counts[s_] = counts.get(s_, 0) + 1
            known = {json.dumps(C.canon(v)) for v in lib.values()}
            shared = sorted((s_ for s_, c in counts.items() if c >= 2 and s_ not in known), key=lambda s_: (-counts[s_], len(s_), s_))
            for k, s_ in enumerate(shared[:2]):
                lib[f"L_{salt_tag}_{g}_{k}"] = C.from_json(json.loads(s_))
        hist.append((g, wk["key"], retained is not None, round(best_md, 4), round(best_lb, 4), C.to_str(inc["S"])))
    return {"retains": retains, "unique_weaknesses": len(set(weaknesses)), "total_runs": total_runs,
            "final_S": C.to_str(inc["S"]), "final_F": C.to_str(inc["F"]), "lib_n": len(lib),
            "meta": meta, "lib": lib, "hist": hist}

if __name__ == "__main__":
    t0 = time.time()
    # Test Phase A on ORIG mixed budgets (16, 32) starting from greedy, 2 replicates
    rA = run_pilot_lineage("greedy", C.ORIG_DOMAINS, [16, 32], 6, True, True, salt_tag="A0")
    print(f"Phase A (ORIG B=16,32, greedy start, 6 gens): retains={rA['retains']}, uniq_wk={rA['unique_weaknesses']}, runs={rA['total_runs']}, elapsed={time.time()-t0:.1f}s")
    for h in rA["hist"]:
        print("  ", h)
    # Test Phase B on UNSEEN domains (SCHED, ROUTE B=20,36) starting from FRESH ucb1 or greedy!
    for start_b in ("greedy", "ucb1"):
        t1 = time.time()
        rB_full = run_pilot_lineage(start_b, C.TRANSFER_DOMAINS, [20, 36], 5, True, True, start_meta=rA["meta"], start_lib=rA["lib"], salt_tag=f"Bfull_{start_b}")
        rB_none = run_pilot_lineage(start_b, C.TRANSFER_DOMAINS, [20, 36], 5, False, False, salt_tag=f"Bnone_{start_b}")
        print(f"\nPhase B ({start_b} start, SCHED/ROUTE B=20,36, 5 gens, {time.time()-t1:.1f}s):")
        print(f"  B_FULL: retains={rB_full['retains']} uniq_wk={rB_full['unique_weaknesses']} S={rB_full['final_S']}")
        print(f"  B_NONE: retains={rB_none['retains']} uniq_wk={rB_none['unique_weaknesses']} S={rB_none['final_S']}")
