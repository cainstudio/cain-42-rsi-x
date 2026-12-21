"""Stage 12 recursive self-improvement search engine.

Extends Stage 11 (reusing core11 CRN oracle/DSL and search11 tree helpers) to attack the
generational plateau and test repeatable second-order RSI:
  1. Multi-dimensional independent weakness discovery (coverage_starvation, over_exploration,
     ident_error, horizon_gap, noise_regret) across domains and budget horizons.
  2. Behavioral deduplication on zero-leakage synthetic probes (eliminates ~13% clone waste).
  3. 3-stage racing compute allocation (screen -> dev refine -> high-power task-clustered
     Bonferroni validation gate) at bit-exact equal compute against Stage 11 and LEGACY controls.
  4. Validated, intron-filtered, utility-tracked primitive library with compositional insertion
     (`compose` + `libleaf`) and causal ablation checks (dead-code introns never counted).
  5. Second-order self-improving process policy (`meta`): weakness-mode-conditioned operator,
     target, delta-feature, and delta-binop posteriors + explicit process self-diagnosis and
     self-correction (stagnation, dev-val overfit gap, clone waste, repeated unimproved weakness).
  6. Clean Phase B knowledge transplant with FULL task-solution reset (incumbent & elites reset
     to baseline), isolating inherited improvement-process knowledge from first-order solutions.
"""
from __future__ import annotations

import copy
import json
import os
import random
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import core12 as C12
from core12 import C, S11

WEAKNESS_MODES = (
    "coverage_starvation",
    "over_exploration",
    "ident_error",
    "horizon_gap",
    "noise_regret",
)
MUT_OPS = ("point", "subtree", "grow", "hoist", "cross", "libleaf", "compose", "macro2")
MUT_OPS_NOLIB = ("point", "subtree", "grow", "hoist", "cross", "macro2")
TARGETS = ("S", "F")
ALL_FEATS = list(C12.ALL_FEATURES)
ALL_BIN = list(C12.ALL_BINARY)

# Phase A arms (all run at exact equal oracle runs per generation)
PHASE_A_ARMS = {
    "S12":        {"mode": "s12", "racing": True,  "meta_use": True,  "meta_learn": True,  "library": True,  "proposal": "mutate", "dedup": True},
    "S12_FROZEN": {"mode": "s12", "racing": True,  "meta_use": False, "meta_learn": False, "library": True,  "proposal": "mutate", "dedup": True},
    "S12_NOLIB":  {"mode": "s12", "racing": True,  "meta_use": True,  "meta_learn": True,  "library": False, "proposal": "mutate", "dedup": True},
    "S11_ORIG":   {"mode": "s11", "racing": False, "meta_use": False, "meta_learn": False, "library": True,  "proposal": "mutate", "dedup": False},
    "RAND12":     {"mode": "s12", "racing": True,  "meta_use": False, "meta_learn": True,  "library": True,  "proposal": "random", "dedup": True},
    "LEGACY":     {"mode": "legacy"},
}

# Phase B arms (fresh lineages on UNSEEN domains; incumbent & elites ALWAYS reset to baseline!)
PHASE_B_ARMS = {
    "B_FULL":        {"inherit_meta": True,  "inherit_lib": True,  "meta_use": True,  "meta_learn": True,  "library": True,  "source": "S12"},
    "B_META_ONLY":   {"inherit_meta": True,  "inherit_lib": False, "meta_use": True,  "meta_learn": True,  "library": False, "source": "S12"},
    "B_LIB_ONLY":    {"inherit_meta": False, "inherit_lib": True,  "meta_use": False, "meta_learn": False, "library": True,  "source": "S12"},
    "B_NONE_ADAPT":  {"inherit_meta": False, "inherit_lib": False, "meta_use": True,  "meta_learn": True,  "library": True,  "source": None},
    "B_NONE_FROZEN": {"inherit_meta": False, "inherit_lib": False, "meta_use": False, "meta_learn": False, "library": False, "source": None},
    "B_PLACEBO":     {"inherit_meta": True,  "inherit_lib": True,  "meta_use": True,  "meta_learn": True,  "library": True,  "source": "RAND12"},
}


# ------------------------------------------------------------------ process memory (second-order state)
def new_meta() -> Dict[str, Any]:
    return {
        "op": {o: [1.0, 1.0] for o in MUT_OPS},
        "mode_op": {m: {o: [1.0, 1.0] for o in MUT_OPS} for m in WEAKNESS_MODES},
        "mode_target": {m: {t: [1.0, 1.0] for t in TARGETS} for m in WEAKNESS_MODES},
        "mode_feat": {m: {f: [1.0, 1.0] for f in ALL_FEATS} for m in WEAKNESS_MODES},
        "mode_binop": {m: {o: [1.0, 1.0] for o in ALL_BIN} for m in WEAKNESS_MODES},
        "global_feat": {f: [1.0, 1.0] for f in ALL_FEATS},
        "global_binop": {o: [1.0, 1.0] for o in ALL_BIN},
        "prim_credit": {},
        "stagnation": 0,
        "temp_boost": 0.0,
        "process_updates": 0,
        "process_corrections": 0,
    }


def shrink_meta_for_inheritance(meta: Dict[str, Any], shrink: float = 0.65, cap: float = 18.0) -> Dict[str, Any]:
    """Calibrated Bayesian shrinkage when transplanting learned process policy to a fresh lineage.
    Resets transient counters (stagnation/temp_boost) while preserving learned priors."""
    out = new_meta()

    def _s(pair):
        a = min(cap, 1.0 + shrink * (float(pair[0]) - 1.0))
        b = min(cap, 1.0 + shrink * (float(pair[1]) - 1.0))
        return [round(max(1.0, a), 4), round(max(1.0, b), 4)]

    for o in MUT_OPS:
        if o in meta.get("op", {}):
            out["op"][o] = _s(meta["op"][o])
    for m in WEAKNESS_MODES:
        for tbl in ("mode_op", "mode_target", "mode_feat", "mode_binop"):
            src = meta.get(tbl, {}).get(m, {})
            for k in out[tbl][m]:
                if k in src:
                    out[tbl][m][k] = _s(src[k])
    for f in ALL_FEATS:
        if f in meta.get("global_feat", {}):
            out["global_feat"][f] = _s(meta["global_feat"][f])
    for o in ALL_BIN:
        if o in meta.get("global_binop", {}):
            out["global_binop"][o] = _s(meta["global_binop"][o])
    for pname, pair in meta.get("prim_credit", {}).items():
        out["prim_credit"][pname] = _s(pair)
    out["inherited_updates"] = int(meta.get("process_updates", 0))
    return out


def _sample_beta(rng: random.Random, table: Dict[str, List[float]], keys: Tuple[str, ...] | List[str], temp: float = 1.0) -> str:
    best_k, best_v = keys[0], -1.0
    for k in keys:
        a, b = table[k]
        if temp > 1.0:
            a = 1.0 + (a - 1.0) / temp
            b = 1.0 + (b - 1.0) / temp
        v = rng.betavariate(max(0.5, a), max(0.5, b))
        if v > best_v:
            best_v, best_k = v, k
    return best_k


def _sample_feature(rng: random.Random, meta: Dict[str, Any], mode: str, use_meta: bool, temp: float) -> str:
    if not use_meta:
        return rng.choice(ALL_FEATS)
    # Blend mode-conditioned and global feature posteriors
    tbl_m = meta["mode_feat"][mode]
    tbl_g = meta["global_feat"]
    ws = []
    for f in ALL_FEATS:
        am, bm = tbl_m[f]
        ag, bg = tbl_g[f]
        a = 1.0 + 0.65 * (am - 1.0) + 0.35 * (ag - 1.0)
        b = 1.0 + 0.65 * (bm - 1.0) + 0.35 * (bg - 1.0)
        if temp > 1.0:
            a = 1.0 + (a - 1.0) / temp
            b = 1.0 + (b - 1.0) / temp
        mu = a / (a + b)
        ws.append((f, mu * mu))
    tot = sum(w for _, w in ws)
    x = rng.random() * tot
    acc = 0.0
    for f, w in ws:
        acc += w
        if x <= acc:
            return f
    return ws[-1][0]


def _sample_binop(rng: random.Random, meta: Dict[str, Any], mode: str, use_meta: bool, temp: float) -> str:
    if not use_meta:
        return rng.choice(ALL_BIN)
    tbl = {}
    for o in ALL_BIN:
        am, bm = meta["mode_binop"][mode][o]
        ag, bg = meta["global_binop"][o]
        tbl[o] = [1.0 + 0.65 * (am - 1.0) + 0.35 * (ag - 1.0), 1.0 + 0.65 * (bm - 1.0) + 0.35 * (bg - 1.0)]
    return _sample_beta(rng, tbl, ALL_BIN, temp)


def _sample_prim(rng: random.Random, lib: Dict[str, Any], meta: Dict[str, Any], use_meta: bool, temp: float) -> Optional[str]:
    names = sorted(lib.keys())
    if not names:
        return None
    if not use_meta:
        return rng.choice(names)
    tbl = {k: meta["prim_credit"].get(k, [1.5, 1.0]) for k in names}
    return _sample_beta(rng, tbl, names, temp)


# ------------------------------------------------------------------ mutation & proposal
def rand_leaf12(rng, lib, meta, mode, use_meta, temp):
    x = rng.random()
    if lib and x < 0.22:
        return ("L", _sample_prim(rng, lib, meta, use_meta, temp))
    if x < 0.36:
        return ("c", round(rng.choice([rng.uniform(0.05, 2.0), rng.uniform(0.05, 0.5), rng.choice([0.2, 0.5, 1.0, 1.5, 2.0])]), 4))
    return ("f", _sample_feature(rng, meta, mode, use_meta, temp))


def rand_tree12(rng, d, lib, meta, mode, use_meta, temp):
    if d <= 1 or rng.random() < 0.32:
        return rand_leaf12(rng, lib, meta, mode, use_meta, temp)
    if rng.random() < 0.68:
        op = _sample_binop(rng, meta, mode, use_meta, temp)
    else:
        op = rng.choice(C12.ALL_UNARY + C12.ALL_TERNARY)
    return tuple([op] + [rand_tree12(rng, d - 1, lib, meta, mode, use_meta, temp) for _ in range(C.ARITY[op])])


def mutate_expr12(e, rng, lib, donors, op, meta, mode, use_meta, temp):
    ps = list(S11.paths(e))
    p = rng.choice(ps)
    node = S11.get(e, p)
    if op == "point":
        if node[0] == "c":
            v = node[1] * (2 ** rng.gauss(0, 0.7)) if node[1] else rng.uniform(0.05, 1.0)
            new = ("c", round(v, 4))
        elif node[0] == "f":
            new = rand_leaf12(rng, {}, meta, mode, use_meta, temp)
        elif node[0] == "L":
            pn = _sample_prim(rng, lib, meta, use_meta, temp)
            new = ("L", pn) if pn else rand_leaf12(rng, {}, meta, mode, use_meta, temp)
        else:
            same = [o for o in C.OPS if C.ARITY[o] == C.ARITY[node[0]]]
            new = tuple([rng.choice(same)] + list(node[1:]))
    elif op == "subtree":
        new = rand_tree12(rng, rng.randint(1, 3), lib, meta, mode, use_meta, temp)
    elif op == "grow":
        o = _sample_binop(rng, meta, mode, use_meta, temp)
        other = rand_tree12(rng, 2, lib, meta, mode, use_meta, temp)
        new = (o, node, other) if rng.random() < 0.5 else (o, other, node)
    elif op == "hoist":
        new = rng.choice(node[1:]) if node[0] not in ("c", "f", "L") else rand_leaf12(rng, lib, meta, mode, use_meta, temp)
    elif op == "cross" and donors:
        d = rng.choice(donors)
        new = S11.get(d, rng.choice(list(S11.paths(d))))
    elif op == "libleaf" and lib:
        new = ("L", _sample_prim(rng, lib, meta, use_meta, temp))
    elif op == "compose" and lib:
        # Compositional reuse: combine existing node with a utility-sampled library primitive
        o = _sample_binop(rng, meta, mode, use_meta, temp)
        prim = ("L", _sample_prim(rng, lib, meta, use_meta, temp))
        new = (o, node, prim) if rng.random() < 0.5 else (o, prim, node)
    elif op == "macro2":
        e1, ok1 = mutate_expr12(e, rng, lib, donors, rng.choice(["grow", "subtree", "point"]), meta, mode, use_meta, temp)
        if not ok1:
            return e, False
        return mutate_expr12(e1, rng, lib, donors, rng.choice(["grow", "point", "hoist"]), meta, mode, use_meta, temp)
    else:
        new = rand_tree12(rng, 2, lib, meta, mode, use_meta, temp)

    out = S11.put(e, p, new)
    if C.size(out) > C.MAX_NODES or C.depth(out) > C.MAX_DEPTH:
        return e, False
    return out, True


# ------------------------------------------------------------------ multi-dimensional weakness discovery
def rich_profile(rows) -> Dict[str, Any]:
    by_dom: Dict[str, Dict[str, float]] = {}
    by_budget: Dict[int, Dict[str, float]] = {}
    for dom, uid, s, v, d in rows:
        b = by_dom.setdefault(dom, {"n": 0, "regret": 0.0, "cov": 0, "idf": 0, "dist": 0.0, "used": 0.0})
        b["n"] += 1
        b["regret"] += 1.0 - v
        b["cov"] += int(d["coverage_fail"])
        b["idf"] += int(d["ident_fail"])
        b["dist"] += d["distinct"]
        b["used"] += d["used"]
        bud = int(d["used"])
        bb = by_budget.setdefault(bud, {"n": 0, "regret": 0.0})
        bb["n"] += 1
        bb["regret"] += 1.0 - v

    dom_prof = {}
    for dom, b in sorted(by_dom.items()):
        n = b["n"]
        cov = b["cov"] / n
        idf = b["idf"] / n
        cond_id = idf / max(1e-9, 1.0 - cov) if cov < 0.99 else 0.0
        dist_ratio = b["dist"] / max(1.0, b["used"])
        dom_prof[dom] = {
            "mean_regret": round(b["regret"] / n, 6),
            "coverage_fail_rate": round(cov, 6),
            "ident_fail_rate": round(idf, 6),
            "cond_ident_fail_rate": round(cond_id, 6),
            "distinct_per_budget": round(dist_ratio, 6),
            "n": int(n),
        }
    bud_prof = {str(k): round(v["regret"] / v["n"], 6) for k, v in sorted(by_budget.items())}
    return {"by_domain": dom_prof, "by_budget_regret": bud_prof}


def diagnose_weakness(prof: Dict[str, Any], prev_weaknesses: List[str], stagnation: int = 0) -> Dict[str, Any]:
    """Independently diagnoses the incumbent's dominant weakness from behavioral execution traces."""
    by_dom = prof["by_domain"]
    doms = sorted(by_dom.keys(), key=lambda d: -by_dom[d]["mean_regret"])
    # If stagnating on the exact top domain for >=2 gens and there are >=2 domains, rotate focus
    weak = doms[1] if (stagnation >= 2 and len(doms) >= 2 and prev_weaknesses and prev_weaknesses[-1].startswith(doms[0] + "/")) else doms[0]
    w = by_dom[weak]
    bud_vals = list(prof["by_budget_regret"].values())
    horizon_gap = (max(bud_vals) - min(bud_vals)) if len(bud_vals) >= 2 else 0.0

    if w["distinct_per_budget"] < 0.48 and w["coverage_fail_rate"] > 0.35:
        mode = "coverage_starvation"
        default_target = "S"
    elif w["distinct_per_budget"] > 0.72 and w["cond_ident_fail_rate"] > 0.32:
        mode = "over_exploration"
        default_target = "S"
    elif w["cond_ident_fail_rate"] > 0.24 and w["ident_fail_rate"] >= 0.10:
        mode = "ident_error"
        default_target = "F" if w["coverage_fail_rate"] < 0.22 else "S"
    elif horizon_gap > 0.14:
        mode = "horizon_gap"
        default_target = "S"
    else:
        mode = "noise_regret"
        default_target = "S"

    key = f"{weak}/{mode}"
    return {
        "weak_domain": weak,
        "failure_mode": mode,
        "default_target": default_target,
        "key": key,
        "regret": w["mean_regret"],
        "horizon_gap": round(horizon_gap, 6),
        "distinct_per_budget": w["distinct_per_budget"],
        "cond_ident_fail": w["cond_ident_fail_rate"],
        "statement": (
            f"In {weak}, regret={w['mean_regret']:.3f} with distinct/B={w['distinct_per_budget']:.2f}, "
            f"cov_fail={w['coverage_fail_rate']:.2f}, cond_id_fail={w['cond_ident_fail_rate']:.2f}, "
            f"horizon_gap={horizon_gap:.3f} -> diagnosed {mode}; target {default_target}."
        ),
    }


# ------------------------------------------------------------------ Stage 11 equal-compute baseline generation
def _run_gen_s11_orig(cfg, tag, gen, state, domains, budgets, suite_key):
    """Stage 11 architecture control at BIT-EXACT equal oracle runs per generation."""
    rng = random.Random(C12.seed_int("gen12_s11", cfg["search_salt"], tag, gen))
    lib = {k: C.from_json(v) for k, v in state["library"].items()}
    lib_origin = dict(state.get("lib_origin", {}))
    inc = S11._from_jsonable(state["incumbent"])
    elites = [S11._from_jsonable(e) for e in state["elites"]]
    S11C = cfg["s11_equal_compute"]

    dev = C12.multi_suite(f"{cfg['search_salt']}|{suite_key}|g{gen}", "dev", domains, budgets, S11C["dev_per_stratum"])
    val = C12.multi_suite(f"{cfg['search_salt']}|{suite_key}|g{gen}", "val", domains, budgets, S11C["val_per_stratum"])
    comp = {"runs": 0, "oracle_calls": 0}

    def ev(p, tasks, seeds, diag=False):
        e = C.evaluate(p, tasks, seeds, with_diag=diag)
        comp["runs"] += e["n_runs"]
        comp["oracle_calls"] += e["oracle_calls"]
        return e

    inc_dev = ev(inc, dev, S11C["dev_seeds"], diag=True)
    prof_s11 = S11.profile(inc_dev["rows"])
    hyp_s11 = S11.hypothesis(prof_s11)
    rprof = rich_profile(inc_dev["rows"])
    wk = diagnose_weakness(rprof, state.get("weaknesses_improved", []), 0)

    donors = [e["S"] for e in elites] + [e["F"] for e in elites]
    cands, seen, tries = [], {inc["id"]}, 0
    K = S11C["K"]
    while len(cands) < K and tries < K * 25:
        tries += 1
        parent = max(rng.sample(elites, min(3, len(elites))), key=lambda e: e.get("_fit", 0.0)) if elites else inc
        target = hyp_s11["edit_target"] if rng.random() < 0.8 else ("F" if hyp_s11["edit_target"] == "S" else "S")
        Sx, Fx = parent["S"], parent["F"]
        if target == "S":
            Sx, origin = S11.mutate_expr(Sx, rng, lib, donors)
        else:
            Fx, origin = S11.mutate_expr(Fx, rng, lib, donors)
        if origin == "rejected_size":
            continue
        p = S11.make_prog(Sx, Fx, lib, f"{target}:{origin}", parent["id"])
        if p["id"] in seen:
            continue
        seen.add(p["id"])
        p["_op"], p["_target"] = origin, target
        cands.append(p)
    # Pad if dedup ever ran short so compute is strictly equal
    while len(cands) < K:
        Sx = C.from_json(C.canon(S11.rand_tree(rng, 2, lib)))
        p = S11.make_prog(Sx, inc["F"], lib, "S:pad", inc["id"])
        p["_op"], p["_target"] = "pad", "S"
        cands.append(p)

    for p in cands:
        e = ev(p, dev, S11C["dev_seeds"])
        p["_fit"] = e["mean"]
    inc["_fit"] = inc_dev["mean"]

    best = max(cands, key=lambda p: p["_fit"])
    vi = ev(inc, val, S11C["val_seeds"])
    vb = ev(best, val, S11C["val_seeds"])
    diffs = [b - a for a, b in zip(vi["scores"], vb["scores"])]
    lb = S11.paired_lower_bound(diffs, cfg["alpha"], cfg["n_boot"], C12.seed_int("s11gate", tag, gen))
    retained = best if lb > 0 else None
    new_inc = retained or inc

    cycle = None
    if retained is not None:
        prev_wk = state.get("weaknesses_improved", [])
        prev_modes = state.get("modes_improved", [])
        func_prims = C12.functional_primitives_used(retained)
        inh_prims = [k for k in func_prims if lib_origin.get(k) != tag]
        own_prims = [k for k in func_prims if lib_origin.get(k) == tag]
        cycle = {
            "weakness": wk["key"],
            "failure_mode": wk["failure_mode"],
            "new_weakness": wk["key"] not in prev_wk,
            "new_failure_mode": wk["failure_mode"] not in prev_modes,
            "structural": C12.shape_differs(inc, retained),
            "functional_prims_used": func_prims,
            "functional_inherited_prim_used": bool(inh_prims),
            "functional_own_prim_used": bool(own_prims),
            "novel_without_inherited_prim": C12.shape_differs(inc, retained) and (not inh_prims),
            "val_gain": round(sum(diffs) / len(diffs), 6),
            "op": retained["_op"],
            "target": retained["_target"],
        }

    pool = {p["id"]: p for p in cands}
    pool[inc["id"]] = inc
    ranked = sorted(pool.values(), key=lambda p: -p["_fit"])
    new_elites = ranked[:cfg["E"]]
    if new_inc["id"] not in {e["id"] for e in new_elites}:
        new_elites = [new_inc] + new_elites[:-1]

    # Stage 11 original library learning
    added = {}
    counts = {}
    for p in ranked[:6]:
        subs = set()
        for e in (p["S"], p["F"]):
            for pa in S11.paths(e):
                s_ = S11.get(e, pa)
                if 3 <= C.size(s_) <= 9 and "('f'" in repr(s_):
                    subs.add(json.dumps(C.canon(s_)))
        for s_ in subs:
            counts[s_] = counts.get(s_, 0) + 1
    known = {json.dumps(C.canon(v)) for v in lib.values()}
    shared = sorted((s_ for s_, c in counts.items() if c >= 2 and s_ not in known), key=lambda s_: (-counts[s_], len(s_), s_))
    for k, s_ in enumerate(shared[:2]):
        name = f"L_{tag.replace('|', '_')}_{gen}_{k}"
        lib[name] = C.from_json(json.loads(s_))
        lib_origin[name] = tag
        added[name] = C.to_str(lib[name])

    strip = lambda p: {k: v for k, v in p.items() if not k.startswith("_")}  # noqa: E731
    new_state = {
        "incumbent": S11._jsonable(strip(new_inc)),
        "elites": [dict(S11._jsonable(strip(e)), _fit=e["_fit"]) for e in new_elites],
        "library": {k: C.canon(v) for k, v in lib.items()},
        "lib_origin": lib_origin,
        "meta": state.get("meta"),
        "weaknesses_improved": state.get("weaknesses_improved", []) + ([cycle["weakness"]] if cycle else []),
        "modes_improved": state.get("modes_improved", []) + ([cycle["failure_mode"]] if cycle else []),
    }
    record = {
        "generation": gen,
        "profile": rprof,
        "weakness": wk,
        "s11_hypothesis": hyp_s11,
        "gates": [{"candidate": best["id"], "dev": best["_fit"], "mean_diff": sum(diffs) / len(diffs),
                   "lower_bound": lb, "retained": retained is not None, "rule": "s11_run_level"}],
        "retained": retained is not None,
        "cycle": cycle,
        "process_diag": None,
        "process_weaknesses": [],
        "library_added": added,
        "library_size": len(lib),
        "compute_runs": comp["runs"],
        "oracle_calls": comp["oracle_calls"],
        "n_candidates": len(cands),
        "incumbent_after": {
            "id": new_inc["id"],
            "S": C.to_str(new_inc["S"]),
            "F": C.to_str(new_inc["F"]),
            "functional_prims": C12.functional_primitives_used(new_inc),
        },
    }
    return new_state, record


# ------------------------------------------------------------------ Stage 12 main generation
def run_generation12(cfg: Dict[str, Any], arm_cfg: Dict[str, Any], tag: str, gen: int,
                     state: Dict[str, Any], domains, budgets, suite_key: str,
                     phase_cfg: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    if arm_cfg.get("mode") == "s11":
        return _run_gen_s11_orig(phase_cfg, tag, gen, state, domains, budgets, suite_key)

    rng = random.Random(C12.seed_int("gen12", phase_cfg["search_salt"], tag, gen))
    lib = {k: C.from_json(v) for k, v in state["library"].items()}
    lib_origin = dict(state.get("lib_origin", {}))
    meta = copy.deepcopy(state.get("meta") or new_meta())
    inc = S11._from_jsonable(state["incumbent"])
    elites = [S11._from_jsonable(e) for e in state["elites"]]
    R = phase_cfg["racing"]

    dev_screen = C12.multi_suite(f"{phase_cfg['search_salt']}|{suite_key}|g{gen}", "dev", domains, budgets, R["screen_per_stratum"])
    dev_full = C12.multi_suite(f"{phase_cfg['search_salt']}|{suite_key}|g{gen}", "dev", domains, budgets, R["full_per_stratum"])
    val = C12.multi_suite(f"{phase_cfg['search_salt']}|{suite_key}|g{gen}", "val", domains, budgets, R["val_per_stratum"])
    comp = {"runs": 0, "oracle_calls": 0}

    def ev(p, tasks, seeds, diag=False):
        e = C.evaluate(p, tasks, seeds, with_diag=diag)
        comp["runs"] += e["n_runs"]
        comp["oracle_calls"] += e["oracle_calls"]
        return e

    # 1. Independent weakness discovery
    inc_screen = ev(inc, dev_screen, R["screen_seeds"], diag=True)
    rprof = rich_profile(inc_screen["rows"])
    wk = diagnose_weakness(rprof, state.get("weaknesses_improved", []), meta["stagnation"] if arm_cfg["meta_use"] else 0)
    mode = wk["failure_mode"]

    # 2. Candidate proposal (with behavioral deduplication on zero-leakage synthetic probes)
    donors = [e["S"] for e in elites] + [e["F"] for e in elites]
    inc_sig = C12.behavior_sig(inc)
    seen_ids = {inc["id"]}
    seen_sigs = {inc_sig}
    cands = []
    tries = 0
    clone_rejects = 0
    K = phase_cfg["K"]
    temp = 1.0 + float(meta.get("temp_boost", 0.0)) if arm_cfg["meta_use"] else 1.0
    ops_avail = MUT_OPS if (arm_cfg["library"] and lib) else MUT_OPS_NOLIB

    while len(cands) < K and tries < K * 35:
        tries += 1
        # Increase parent diversity under stagnation
        if elites and (not arm_cfg["meta_use"] or meta["stagnation"] < 2 or rng.random() < 0.65):
            parent = max(rng.sample(elites, min(3, len(elites))), key=lambda e: e.get("_fit", 0.0))
        else:
            parent = rng.choice(elites) if elites else inc

        if arm_cfg["proposal"] == "random":
            Sx = C.from_json(C.canon(S11.rand_tree(rng, rng.randint(2, 5), {})))
            Fx = ("f", "m") if rng.random() < 0.5 else S11.rand_tree(rng, 3, {})
            op, target = "random", "SF"
        else:
            if arm_cfg["meta_use"]:
                if rng.random() < 0.70:
                    op = _sample_beta(rng, meta["mode_op"][mode], ops_avail, temp)
                else:
                    op = _sample_beta(rng, meta["op"], ops_avail, temp)
                target = _sample_beta(rng, meta["mode_target"][mode], TARGETS, temp)
            else:
                op = rng.choice(ops_avail)
                target = wk["default_target"] if rng.random() < 0.80 else ("F" if wk["default_target"] == "S" else "S")
            Sx, Fx = parent["S"], parent["F"]
            active_lib = lib if arm_cfg["library"] else {}
            if target == "S":
                Sx, ok = mutate_expr12(Sx, rng, active_lib, donors, op, meta, mode, arm_cfg["meta_use"], temp)
            else:
                Fx, ok = mutate_expr12(Fx, rng, active_lib, donors, op, meta, mode, arm_cfg["meta_use"], temp)
            if not ok:
                continue

        p = S11.make_prog(Sx, Fx, lib if arm_cfg["library"] else {}, f"{target}:{op}", parent["id"])
        if p["id"] in seen_ids:
            clone_rejects += 1
            continue
        if arm_cfg["dedup"]:
            sig = C12.behavior_sig(p)
            if sig in seen_sigs:
                clone_rejects += 1
                continue
            seen_sigs.add(sig)
        seen_ids.add(p["id"])
        p["_op"], p["_target"], p["_parent_prog"] = op, target, parent
        cands.append(p)

    # Guarantee strictly exact candidate count K (pad with random DSL if needed)
    while len(cands) < K:
        Sx = C.from_json(C.canon(S11.rand_tree(rng, rng.randint(2, 4), {})))
        p = S11.make_prog(Sx, ("f", "m"), {}, "S:pad", inc["id"])
        p["_op"], p["_target"], p["_parent_prog"] = "subtree", "S", inc
        cands.append(p)

    # 3. 3-stage racing evaluation (screen -> refine -> high-power task-clustered gate)
    for p in cands:
        e = ev(p, dev_screen, R["screen_seeds"])
        p["_screen"] = e["mean"]
    inc_s = inc_screen["mean"]

    top_r = sorted(cands, key=lambda p: -p["_screen"])[:R["refine_top"]]
    inc_dev = ev(inc, dev_full, R["full_seeds"], diag=True)
    inc["_fit"] = inc_dev["mean"]
    inc_weak_dev = S11.domain_mean(inc_dev["rows"], wk["weak_domain"])
    for p in top_r:
        e = ev(p, dev_full, R["full_seeds"], diag=True)
        p["_fit"] = e["mean"]
        p["_weak_dev"] = S11.domain_mean(e["rows"], wk["weak_domain"])
    for p in cands:
        p.setdefault("_fit", p["_screen"] - inc_s + inc["_fit"] - 1.0)

    finalists = sorted(top_r, key=lambda p: -p["_fit"])[:R["validate_top"]]
    vi = ev(inc, val, R["val_seeds"])
    gates = []
    retained = None
    alpha_bonf = phase_cfg["alpha"] / len(finalists)
    overfit_gaps = []
    for p in finalists:
        vb = ev(p, val, R["val_seeds"])
        lb, mean_d = C12.clustered_lower_bound(
            vi["scores"], vb["scores"], len(R["val_seeds"]), alpha_bonf, phase_cfg["n_boot"],
            C12.seed_int("gate12", tag, gen, p["id"]),
        )
        dev_gain = p["_fit"] - inc["_fit"]
        overfit_gaps.append(dev_gain - mean_d)
        is_ret = (lb > 0.0) and (retained is None)
        gates.append({
            "candidate": p["id"],
            "dev_gain": round(dev_gain, 6),
            "val_mean_task_diff": round(mean_d, 6),
            "lower_bound": round(lb, 6),
            "alpha_used": alpha_bonf,
            "retained": is_ret,
            "rule": "task_clustered_bonferroni",
        })
        if is_ret:
            retained = p
    new_inc = retained or inc

    # 4. Process-level self-diagnosis & second-order meta update
    clone_rate = clone_rejects / max(1, tries)
    mean_overfit_gap = sum(overfit_gaps) / len(overfit_gaps) if overfit_gaps else 0.0
    hyp_hits = sum(1 for p in top_r if p["_weak_dev"] > inc_weak_dev)
    hyp_hit_rate = hyp_hits / max(1, len(top_r))
    process_diag = {
        "clone_rejection_rate": round(clone_rate, 4),
        "dev_val_overfit_gap": round(mean_overfit_gap, 4),
        "hyp_weak_domain_hit_rate": round(hyp_hit_rate, 4),
        "stagnation_before": meta["stagnation"],
        "temp_used": round(temp, 3),
    }
    proc_weaknesses = []

    if arm_cfg["meta_learn"]:
        # Delta credit assignment on refined candidates (clean signal, no parent-feature pollution!)
        for p in top_r:
            op_p, tgt_p = p["_op"], p["_target"]
            if op_p not in MUT_OPS:
                continue
            win = p["_fit"] > inc["_fit"]
            idx = 0 if win else 1
            meta["op"][op_p][idx] += 1.0
            meta["mode_op"][mode][op_p][idx] += 1.0
            if tgt_p in TARGETS:
                meta["mode_target"][mode][tgt_p][idx] += 1.0
            # Delta features & binops introduced relative to parent
            par = p["_parent_prog"]
            pf_new, pb_new = C12.extract_features_and_ops(p["S"], lib)
            pf_old, pb_old = C12.extract_features_and_ops(par["S"], lib)
            delta_f = pf_new - pf_old
            delta_b = pb_new - pb_old
            for f in (delta_f or pf_new):
                w_inc = 0.8 if f in delta_f else 0.25
                meta["mode_feat"][mode][f][idx] += w_inc
                meta["global_feat"][f][idx] += w_inc * 0.5
            for b in (delta_b or pb_new):
                w_inc = 0.8 if b in delta_b else 0.25
                meta["mode_binop"][mode][b][idx] += w_inc
                meta["global_binop"][b][idx] += w_inc * 0.5
            # Functional primitive credit
            for pn in C12.functional_primitives_used(p):
                pc = meta["prim_credit"].setdefault(pn, [1.5, 1.0])
                pc[idx] += 1.0

        # Strong credit for validated retains (the ground-truth second-order reward!)
        if retained is not None and retained["_op"] in MUT_OPS:
            op_r, tgt_r = retained["_op"], retained["_target"]
            meta["op"][op_r][0] += 3.0
            meta["mode_op"][mode][op_r][0] += 3.0
            if tgt_r in TARGETS:
                meta["mode_target"][mode][tgt_r][0] += 3.0
            par = retained["_parent_prog"]
            pf_new, pb_new = C12.extract_features_and_ops(retained["S"], lib)
            pf_old, pb_old = C12.extract_features_and_ops(par["S"], lib)
            for f in (pf_new - pf_old) or pf_new:
                meta["mode_feat"][mode][f][0] += 2.5
                meta["global_feat"][f][0] += 1.5
            for b in (pb_new - pb_old) or pb_new:
                meta["mode_binop"][mode][b][0] += 2.5
                meta["global_binop"][b][0] += 1.5
            for pn in C12.functional_primitives_used(retained):
                pc = meta["prim_credit"].setdefault(pn, [1.5, 1.0])
                pc[0] += 3.0
            meta["stagnation"] = 0
            meta["temp_boost"] = 0.0
        else:
            meta["stagnation"] += 1

        # Explicit self-diagnosis & correction of improvement-process weaknesses
        if meta["stagnation"] >= 2:
            meta["temp_boost"] = min(2.0, meta["temp_boost"] + 0.5)
            meta["mode_op"][mode]["macro2"][0] += 1.2
            proc_weaknesses.append({"weakness": "stagnation", "action": f"temp_boost={meta['temp_boost']:.1f};boost_macro2;rotate_focus"})
            meta["process_corrections"] += 1
        if mean_overfit_gap > 0.025:
            meta["mode_op"][mode]["hoist"][0] += 1.2
            proc_weaknesses.append({"weakness": "dev_val_overfit_gap", "action": "boost_hoist_regularization"})
            meta["process_corrections"] += 1
        if clone_rate > 0.35:
            meta["mode_op"][mode]["subtree"][0] += 1.0
            meta["mode_op"][mode]["macro2"][0] += 1.0
            proc_weaknesses.append({"weakness": "high_clone_waste", "action": "boost_subtree_and_macro2"})
            meta["process_corrections"] += 1
        meta["process_updates"] += 1

    # 5. Cycle novelty & functional attribution accounting
    cycle = None
    if retained is not None:
        prev_wk = state.get("weaknesses_improved", [])
        prev_modes = state.get("modes_improved", [])
        func_prims = C12.functional_primitives_used(retained)
        inh_prims = [k for k in func_prims if lib_origin.get(k) != tag]
        own_prims = [k for k in func_prims if lib_origin.get(k) == tag]
        val_gain = next(g["val_mean_task_diff"] for g in gates if g["retained"])
        cycle = {
            "weakness": wk["key"],
            "failure_mode": wk["failure_mode"],
            "new_weakness": wk["key"] not in prev_wk,
            "new_failure_mode": wk["failure_mode"] not in prev_modes,
            "structural": C12.shape_differs(inc, retained),
            "functional_prims_used": func_prims,
            "functional_inherited_prim_used": bool(inh_prims),
            "functional_own_prim_used": bool(own_prims),
            "novel_without_inherited_prim": C12.shape_differs(inc, retained) and (not inh_prims),
            "val_gain": val_gain,
            "op": retained["_op"],
            "target": retained["_target"],
        }

    # 6. Elites + validated, intron-filtered functional library learning
    pool = {p["id"]: p for p in cands}
    pool[inc["id"]] = inc
    ranked = sorted(pool.values(), key=lambda p: -p["_fit"])
    new_elites = ranked[:phase_cfg["E"]]
    if new_inc["id"] not in {e["id"] for e in new_elites}:
        new_elites = [new_inc] + new_elites[:-1]

    added = {}
    if arm_cfg["library"]:
        known_canon = {json.dumps(C.canon(v)) for v in lib.values()}
        known_sigs = {C12.expr_probe_vec(v, lib) for v in lib.values()}
        candidates_for_lib = []
        # Priority 1: functional subtrees from the validated retained improvement!
        if retained is not None:
            for e in (retained["S"], retained["F"]):
                for pa in S11.paths(e):
                    s_ = S11.get(e, pa)
                    if 3 <= C.size(s_) <= 10 and C12.expr_is_arm_varying(s_, lib):
                        cs = json.dumps(C.canon(s_))
                        if cs not in known_canon:
                            candidates_for_lib.append((100, C.size(s_), cs, s_, 3.0))
        # Priority 2: subtrees shared by >=2 improving refined elites (_fit > inc_fit)
        improving = [p for p in top_r if p["_fit"] > inc["_fit"]]
        counts = {}
        expr_map = {}
        for p in improving:
            subs = set()
            for e in (p["S"], p["F"]):
                for pa in S11.paths(e):
                    s_ = S11.get(e, pa)
                    if 3 <= C.size(s_) <= 10 and C12.expr_is_arm_varying(s_, lib):
                        cs = json.dumps(C.canon(s_))
                        subs.add(cs)
                        expr_map[cs] = s_
            for cs in subs:
                counts[cs] = counts.get(cs, 0) + 1
        for cs, cnt in counts.items():
            if cnt >= 2 and cs not in known_canon:
                candidates_for_lib.append((cnt, C.size(expr_map[cs]), cs, expr_map[cs], 1.5))

        candidates_for_lib.sort(key=lambda x: (-x[0], x[1], x[2]))
        k_added = 0
        for prio, sz, cs, expr_obj, init_a in candidates_for_lib:
            if k_added >= phase_cfg["lib_add"] or len(lib) >= phase_cfg.get("max_library_size", 16):
                break
            if cs in known_canon:
                continue
            psig = C12.expr_probe_vec(expr_obj, lib)
            if psig in known_sigs:
                continue
            name = f"L_{tag.replace('|', '_')}_{gen}_{k_added}"
            lib[name] = expr_obj
            lib_origin[name] = tag
            meta["prim_credit"][name] = [init_a, 1.0]
            known_canon.add(cs)
            known_sigs.add(psig)
            added[name] = {"expr": C.to_str(expr_obj), "from_retained": prio == 100}
            k_added += 1

    strip = lambda p: {k: v for k, v in p.items() if not k.startswith("_")}  # noqa: E731
    new_state = {
        "incumbent": S11._jsonable(strip(new_inc)),
        "elites": [dict(S11._jsonable(strip(e)), _fit=e["_fit"]) for e in new_elites],
        "library": {k: C.canon(v) for k, v in lib.items()},
        "lib_origin": lib_origin,
        "meta": meta,
        "weaknesses_improved": state.get("weaknesses_improved", []) + ([cycle["weakness"]] if cycle else []),
        "modes_improved": state.get("modes_improved", []) + ([cycle["failure_mode"]] if cycle else []),
    }
    record = {
        "generation": gen,
        "profile": rprof,
        "weakness": wk,
        "gates": gates,
        "retained": retained is not None,
        "cycle": cycle,
        "process_diag": process_diag,
        "process_weaknesses": proc_weaknesses,
        "library_added": added,
        "library_size": len(lib),
        "compute_runs": comp["runs"],
        "oracle_calls": comp["oracle_calls"],
        "n_candidates": len(cands),
        "incumbent_after": {
            "id": new_inc["id"],
            "S": C.to_str(new_inc["S"]),
            "F": C.to_str(new_inc["F"]),
            "functional_prims": C12.functional_primitives_used(new_inc),
        },
    }
    return new_state, record


# ------------------------------------------------------------------ Lineage execution & Phase B transplant
def initial_state12(start_program: str) -> Dict[str, Any]:
    s = S11._jsonable(C.SEED_PROGRAMS[start_program])
    return {
        "incumbent": s,
        "elites": [dict(s, _fit=0.0)],
        "library": {},
        "lib_origin": {},
        "meta": new_meta(),
        "weaknesses_improved": [],
        "modes_improved": [],
    }


def build_phase_b_start_state(start_program: str, source_final: Optional[Dict[str, Any]], pb_cfg: Dict[str, Any]) -> Dict[str, Any]:
    """CRITICAL SECOND-ORDER ISOLATION: incumbent and elites are ALWAYS reset to baseline!
    Only non-solution knowledge (learned process policy meta and/or functional library) is transplanted."""
    st = initial_state12(start_program)
    if source_final is not None and pb_cfg["inherit_lib"]:
        st["library"] = copy.deepcopy(source_final.get("library", {}))
        st["lib_origin"] = {k: f"inherited:{source_final['arm']}|rep{source_final['rep']}" for k in st["library"]}
    if source_final is not None and pb_cfg["inherit_meta"] and source_final.get("meta"):
        st["meta"] = shrink_meta_for_inheritance(source_final["meta"])
        if not pb_cfg["inherit_lib"]:
            st["meta"]["prim_credit"] = {}
    return st


def run_lineage12(phase: str, phase_cfg: Dict[str, Any], arm: str, rep: int, outdir: Path,
                  domains, budgets, G: int, start_program: str, arm_cfg: Dict[str, Any],
                  start_state: Optional[Dict[str, Any]] = None, suite_key: Optional[str] = None,
                  ledger=None) -> Dict[str, Any]:
    """Hash-chained, crash-resumable lineage runner with optional authorization ledger."""
    tag = f"{phase}|{arm}|{rep}"
    suite_key = suite_key or tag
    d = outdir / phase / arm / f"rep{rep}"
    d.mkdir(parents=True, exist_ok=True)
    state = copy.deepcopy(start_state) if start_state is not None else initial_state12(start_program)
    genesis_payload = {"phase": phase, "arm": arm, "rep": rep, "start_program": start_program,
                       "domains": list(domains), "budgets": list(budgets), "start": state}
    prev = "GENESIS:" + C12.h_json(genesis_payload)

    for g in range(G):
        ck = d / f"G{g}.json"
        if ck.exists():
            c = json.loads(ck.read_text())
            body = {k: v for k, v in c.items() if k != "hash"}
            if c.get("prev_hash") != prev or C12.h_json(body) != c.get("hash"):
                raise SystemExit(f"checkpoint chain broken at {ck}")
            if ledger is not None:
                ledger.reconcile_checkpoint(phase, arm, rep, g, c["hash"])
            state, prev = c["state"], c["hash"]
            continue

        if ledger is not None:
            ledger.check_budget_before(phase, arm, rep, g, phase_cfg["expected_runs_per_gen"])
        state, rec = run_generation12(phase_cfg, arm_cfg, tag, g, state, domains, budgets, suite_key, phase_cfg)
        body = {"phase": phase, "arm": arm, "rep": rep, "generation": g, "prev_hash": prev, "state": state, "record": rec}
        body["hash"] = C12.h_json(body)
        if ledger is not None:
            ledger.record_commit(phase, arm, rep, g, body["hash"], rec["compute_runs"])
        tmp = ck.with_suffix(".tmp")
        tmp.write_text(json.dumps(body, sort_keys=True))
        os.replace(tmp, ck)
        prev = body["hash"]

    final = {
        "phase": phase,
        "arm": arm,
        "rep": rep,
        "start_program": start_program,
        "final_hash": prev,
        "incumbent": state["incumbent"],
        "library": state["library"],
        "lib_origin": state["lib_origin"],
        "meta": state["meta"],
        "weaknesses_improved": state["weaknesses_improved"],
        "modes_improved": state["modes_improved"],
    }
    (d / "FINAL.json").write_text(json.dumps(final, sort_keys=True, indent=1))
    return final


def run_legacy_lineage12(phase_cfg: Dict[str, Any], rep: int, outdir: Path, domains, budgets, G: int) -> Dict[str, Any]:
    """LEGACY RSI-X control at exact equal oracle runs per generation."""
    from improver.evaluation_engine.evaluator import evaluate_mechanism
    from improver.candidate_generation.generator import generate_candidates
    from improver.invention_engine.invent import invent_mechanisms
    from improver.adaptive_selection.selector import AdaptiveSelector
    from improver.self_modification.self_modify import DEFAULT_POLICY

    S11C = phase_cfg["s11_equal_compute"]
    d = outdir / "phase_a" / "LEGACY" / f"rep{rep}"
    d.mkdir(parents=True, exist_ok=True)
    policy = copy.deepcopy(DEFAULT_POLICY)
    K = S11C["K"]
    policy["discovery_budget"] = K
    inc = copy.deepcopy(C.LEGACY_BASELINES["legacy_baseline_eps0.3"])
    gens = []
    for g in range(G):
        salt = f"{phase_cfg['search_salt']}|phase_a|LEGACY|{rep}|g{g}"
        rng = random.Random(C12.seed_int("legacy12", salt))
        dev = C12.multi_suite(salt, "dev", domains, budgets, S11C["dev_per_stratum"])
        val = C12.multi_suite(salt, "val", domains, budgets, S11C["val_per_stratum"])
        sel = AdaptiveSelector(policy)
        inc_dev = evaluate_mechanism(inc, dev, S11C["dev_seeds"])["mean_quality"]
        best, best_dev = inc, inc_dev
        n_eval = 0
        invented = invent_mechanisms(rng, int(policy["invention_quota"]), salt=f"g{g}")

        def ev_one(c):
            nonlocal best, best_dev, n_eval
            if n_eval >= K:
                return
            sc = evaluate_mechanism(c, dev, S11C["dev_seeds"])["mean_quality"]
            n_eval += 1
            delta = sc - best_dev
            sel.observe(c.get("origin", "unknown"), delta)
            if delta > float(policy.get("accept_margin", 0.0)):
                best, best_dev = c, sc

        for c in invented:
            ev_one(c)
        remaining = max(0, K - n_eval)
        batch = max(2, remaining // 4) if remaining else 0
        while n_eval < K:
            n = min(batch, K - n_eval)
            for c in generate_candidates(best, rng, n=n, policy=policy, adaptive=sel):
                ev_one(c)
        bh = evaluate_mechanism(best, val, S11C["val_seeds"])["mean_quality"]
        ph = evaluate_mechanism(inc, val, S11C["val_seeds"])["mean_quality"]
        adopted = bh > ph
        dev_runs = (1 + n_eval) * len(dev) * len(S11C["dev_seeds"])
        val_runs = 2 * len(val) * len(S11C["val_seeds"])
        gens.append({
            "generation": g,
            "candidates_evaluated": n_eval,
            "compute_runs": dev_runs + val_runs,
            "dev_best": best_dev,
            "hold_best": bh,
            "hold_parent": ph,
            "retained": adopted,
            "candidate": best.get("id"),
        })
        if adopted:
            inc = best
    final = {"phase": "phase_a", "arm": "LEGACY", "rep": rep, "incumbent": inc, "generations": gens}
    (d / "FINAL.json").write_text(json.dumps(final, sort_keys=True, indent=1, default=str))
    return final
