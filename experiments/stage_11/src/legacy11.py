"""LEGACY arm: the RSI-X G0-G5 mechanism-discovery loop (run_rsix.run_generation phase A), driven
by the legacy improver modules unchanged, at the same candidate budget per generation as Stage 11.
Its own decisions use the legacy evaluator (noise keyed by mechanism id) and the legacy adoption
rule (best_hold > parent_hold). Only the final mechanism is scored by Stage 11 on the untouched test."""
from __future__ import annotations

import copy
import hashlib
import json
import random
from pathlib import Path

import core11 as C
from improver.evaluation_engine.evaluator import evaluate_mechanism, make_task_suite
from improver.candidate_generation.generator import generate_candidates
from improver.invention_engine.invent import invent_mechanisms
from improver.adaptive_selection.selector import AdaptiveSelector
from improver.self_modification.self_modify import DEFAULT_POLICY


def run_lineage(cfg, rep, outdir: Path):
    d = outdir / "LEGACY" / f"rep{rep}"
    d.mkdir(parents=True, exist_ok=True)
    policy = copy.deepcopy(DEFAULT_POLICY)
    policy["discovery_budget"] = cfg["K"]
    inc = copy.deepcopy(C.LEGACY_BASELINES["legacy_baseline_eps0.3"])
    seeds = cfg["dev_seeds"]
    hold_seeds = cfg["val_seeds"]
    gens = []
    for g in range(cfg["G"]):
        salt = f"{cfg['search_salt']}|LEGACY|{rep}|g{g}"
        rng = random.Random(hashlib.sha256(f"gen{g}|{salt}".encode()).hexdigest())
        dev = make_task_suite(salt, "dev", cfg["dev_per_domain"], budget=cfg["budget"])
        hold = make_task_suite(salt, "hold", cfg["val_per_domain"], budget=cfg["budget"])
        sel = AdaptiveSelector(policy)
        inc_dev = evaluate_mechanism(inc, dev, seeds)["mean_quality"]
        best, best_dev = inc, inc_dev
        n_eval = 0
        invented = invent_mechanisms(rng, int(policy["invention_quota"]), salt=f"g{g}")

        def ev(c):
            nonlocal best, best_dev, n_eval
            sc = evaluate_mechanism(c, dev, seeds)["mean_quality"]
            n_eval += 1
            delta = sc - best_dev
            sel.observe(c.get("origin", "unknown"), delta)
            if delta > float(policy.get("accept_margin", 0.0)):
                best, best_dev = c, sc
        for c in invented:
            ev(c)
        remaining = max(0, cfg["K"] - len(invented))
        batch = max(2, remaining // 4) if remaining else 0
        produced = 0
        while produced < remaining:
            n = min(batch, remaining - produced)
            for c in generate_candidates(best, rng, n=n, policy=policy, adaptive=sel):
                ev(c)
            produced += n
        bh = evaluate_mechanism(best, hold, hold_seeds)["mean_quality"]
        ph = evaluate_mechanism(inc, hold, hold_seeds)["mean_quality"]
        adopted = bh > ph
        gens.append({"generation": g, "candidates_evaluated": n_eval, "dev_runs": n_eval * len(dev) * len(seeds) + len(dev) * len(seeds),
                     "val_runs": 2 * len(hold) * len(hold_seeds), "dev_best": best_dev, "hold_best": bh, "hold_parent": ph,
                     "adopted": adopted, "candidate": best.get("id")})
        if adopted:
            inc = best
    final = {"arm": "LEGACY", "rep": rep, "incumbent": inc, "generations": gens}
    (d / "FINAL.json").write_text(json.dumps(final, sort_keys=True, indent=1, default=str))
    return final
