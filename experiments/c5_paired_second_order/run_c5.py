#!/usr/bin/env python3
"""C5: paired, public-randomness-seeded second-order test (corrects C4 design flaws).

Fixes relative to C4 (see C4_AUDIT.md):
  1. Common random numbers: every arm in episode e uses the SAME task salt (C4 put the arm label in the salt,
     so arms saw different tasks and were not paired).
  2. The random control is a uniformly drawn candidate (index from public randomness), not the worst-screened one.
  3. Selection and the primary metric use VALIDATED gain on disjoint validation tasks, not in-sample dev yield.
  4. All salts and the candidate-generation seed derive from a drand round published AFTER this file is committed.
Run only from a committed revision. Writes only under experiments/c5_paired_second_order/.
"""
from __future__ import annotations
import argparse, hashlib, json, math, os, random, statistics, sys, urllib.request
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from improver.evaluation_engine.evaluator import evaluate_mechanism, evaluate_policy, make_task_suite
from improver.self_modification.self_modify import propose_policy_mutation, DEFAULT_POLICY

BASE_MECH = {"id": "baseline", "strategy": "epsilon_greedy", "epsilon": 0.3, "ucb_c": 1.0, "prior": 0.5, "warmup": 1, "kind": "param"}
CHAIN = "8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce"
RELAYS = ["https://api.drand.sh", "https://drand.cloudflare.com", "https://api2.drand.sh", "https://api3.drand.sh"]
PREREG = dict(episodes=200, candidates=8, screen_episodes=20, discovery_budget=24, eval_budget=16,
              dev_per_domain=3, val_per_domain=4, val_seeds=2, boot=10000, perm=20000, alpha=0.05)

def fetch_randomness(rnd):
    got = {}
    for r in RELAYS:
        try:
            req = urllib.request.Request(f"{r}/{CHAIN}/public/{rnd}", headers={"User-Agent": "rsix-c5-verifier/1.0"})
            d = json.load(urllib.request.urlopen(req, timeout=15))
            if int(d["round"]) == rnd: got[r] = d["randomness"]
        except Exception:
            pass
    vals = list(got.values())
    best = max(set(vals), key=vals.count) if vals else None
    if not best or vals.count(best) < 2:
        sys.exit(f"ERROR: fewer than 2 agreeing drand relays for round {rnd}: {got}")
    return best, sorted(got)

def h(randomness, tag): return int(hashlib.sha256(f"{randomness}:c5:{tag}".encode()).hexdigest()[:12], 16)
def mean(xs): return sum(xs) / len(xs)
def sd(xs): return statistics.stdev(xs) if len(xs) > 1 else 0.0

def boot_ci(xs, n, seed=0):
    rng = random.Random(seed); m = []
    for _ in range(n): m.append(mean([xs[rng.randrange(len(xs))] for _ in xs]))
    m.sort(); return [m[int(0.025 * n)], m[int(0.975 * n) - 1]]

def perm_p(diffs, n, seed=0):
    """one-sided paired sign-flip p for mean(diff) > 0"""
    rng = random.Random(seed); obs = mean(diffs); c = 0
    for _ in range(n):
        if mean([d if rng.random() < 0.5 else -d for d in diffs]) >= obs - 1e-12: c += 1
    return (c + 1) / (n + 1)

def cap(p, db, eb):
    p = dict(p); p["discovery_budget"] = db; p["eval_budget"] = eb
    p["invention_quota"] = min(int(p.get("invention_quota", 2)), 4, db); p.setdefault("inner_selection", "dev"); return p

def episode(policy, salt, val_salt, cfg, db=None):
    pol = cap(policy, db or cfg["discovery_budget"], cfg["eval_budget"])
    res = evaluate_policy(pol, salt=salt, dev_per_domain=cfg["dev_per_domain"], seeds=[0])
    vt = make_task_suite(val_salt, "val", cfg["val_per_domain"], budget=cfg["eval_budget"])
    seeds = list(range(cfg["val_seeds"]))
    base = evaluate_mechanism(BASE_MECH, vt, seeds)["mean_quality"]
    best = evaluate_mechanism(res["best_mechanism"], vt, seeds)["mean_quality"]
    return {"policy_id": pol["id"], "discovery_budget": pol["discovery_budget"], "yield_in_sample": res["improvement"],
            "accepted": res["accepted"], "evals": res["evals"], "val_gain": best - base, "base_val": base, "best_val": best}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, required=True, help="drand round fixed in PREREGISTRATION.md")
    ap.add_argument("--randomness", help="offline re-run: the round's randomness (checked against relays if online)")
    ap.add_argument("--episodes", type=int, default=PREREG["episodes"], help="must equal the preregistered value for a confirmatory run")
    ap.add_argument("--out", default=str(ROOT / "experiments/c5_paired_second_order/results.json"))
    a = ap.parse_args()
    cfg = dict(PREREG); cfg["episodes"] = a.episodes
    confirmatory = a.episodes == PREREG["episodes"]
    if a.randomness: rnd, relays = a.randomness, ["offline-supplied"]
    else: rnd, relays = fetch_randomness(a.round)
    # 1. candidates from public-randomness seed
    cands = propose_policy_mutation(DEFAULT_POLICY, random.Random(h(rnd, "candidates")), n=cfg["candidates"])
    for i, c in enumerate(cands): c["id"] = f"c5cand{i}_{c.get('id','')}"
    # 2. screen all candidates on the SAME screen salts, by validated gain
    screen = []
    for c in cands:
        rows = [episode(c, f"c5_{h(rnd,'s')}_screen_{k}", f"c5_{h(rnd,'s')}_screenval_{k}", cfg) for k in range(cfg["screen_episodes"])]
        screen.append({"policy": c, "screen_val_gain": mean([r["val_gain"] for r in rows]), "rows": rows})
    sel_i = max(range(len(screen)), key=lambda i: (screen[i]["screen_val_gain"], -i))
    others = [i for i in range(len(screen)) if i != sel_i]
    rnd_i = others[h(rnd, "random_arm") % len(others)]
    arms = {"frozen_g0": dict(DEFAULT_POLICY, id="policy_g0_frozen"),
            "no_change": dict(DEFAULT_POLICY, id="policy_g0_nochange"),   # same policy, different search seed: noise floor
            "selected": screen[sel_i]["policy"], "random": screen[rnd_i]["policy"],
            "extra_compute": dict(DEFAULT_POLICY, id="policy_g0_extra")}
    # 3. confirmation: every arm sees identical tasks per episode (common random numbers)
    rows = []
    for e in range(cfg["episodes"]):
        salt, vsalt = f"c5_{h(rnd,'c')}_confirm_{e}", f"c5_{h(rnd,'c')}_val_{e}"
        for name, pol in arms.items():
            r = episode(pol, salt, vsalt, cfg, db=cfg["discovery_budget"] * 2 if name == "extra_compute" else None)
            r.update(arm=name, episode=e); rows.append(r)
    S = lambda arm, k="val_gain": [r[k] for r in rows if r["arm"] == arm]
    def contrast(x, y, k="val_gain"):
        d = [p - q for p, q in zip(S(x, k), S(y, k))]
        return {"mean": mean(d), "sd": sd(d), "ci95_boot": boot_ci(d, cfg["boot"]), "p_one_sided_perm": perm_p(d, cfg["perm"])}
    C = {"H1_selected_minus_frozen": contrast("selected", "frozen_g0"), "H2_selected_minus_random": contrast("selected", "random")}
    ps = sorted(C, key=lambda k: C[k]["p_one_sided_perm"])
    for j, k in enumerate(ps):   # Holm
        C[k]["p_holm"] = min(1.0, max(C[q]["p_one_sided_perm"] * (len(ps) - i) for i, q in enumerate(ps[:j + 1])))
        C[k]["supported"] = bool(confirmatory and C[k]["p_holm"] < cfg["alpha"] and C[k]["ci95_boot"][0] > 0)
    D = {"D1_extra_compute_minus_frozen": contrast("extra_compute", "frozen_g0"),
         "D2_noise_floor_nochange_minus_frozen": contrast("no_change", "frozen_g0"),
         "D3_selected_minus_frozen_in_sample_yield": contrast("selected", "frozen_g0", "yield_in_sample"),
         "D4_selected_minus_no_change": contrast("selected", "no_change")}
    verdict = ("SUPPORTED (this synthetic harness only)" if C["H1_selected_minus_frozen"]["supported"]
               else "NOT SUPPORTED / INCONCLUSIVE") if confirmatory else "EXPLORATORY (non-preregistered episode count)"
    out = {"meta": {"timestamp": datetime.now(timezone.utc).isoformat(),
                    "git_commit": os.popen(f"git -C {ROOT} rev-parse HEAD").read().strip(),
                    "argv": sys.argv, "drand_round": a.round, "randomness": rnd, "relays_agreeing": relays,
                    "confirmatory": confirmatory},
           "config": cfg, "selected_index": sel_i, "random_index": rnd_i,
           "screening": [{"policy": s["policy"], "screen_val_gain": s["screen_val_gain"], "rows": s["rows"]} for s in screen],
           "arms": arms, "rows": rows,
           "arm_means": {k: {"val_gain": mean(S(k)), "yield_in_sample": mean(S(k, "yield_in_sample"))} for k in arms},
           "primary": C, "descriptive": D, "verdict": verdict}
    Path(a.out).write_text(json.dumps(out, indent=1, sort_keys=True))
    print(json.dumps({"verdict": verdict, "primary": C, "descriptive": {k: {"mean": v["mean"], "ci95_boot": v["ci95_boot"]} for k, v in D.items()}}, indent=1))

if __name__ == "__main__":
    main()
