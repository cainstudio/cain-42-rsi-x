"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev4: sensitivity of the donor-change threshold tau (blocker X11). No oracle runs.

tau = 0.147 stays PROPOSED. Nothing here changes it, and nothing here may be used to tune it: the only
learned states examined are the 32 published Stage 13 B13_NONE_ADAPT final states (descriptive only; Stage 15
donors will be grown under a different design). Stage 15 outcome data do not exist.

1. tau under alternative detection conventions, by an independent route: noncentral chi-square power
   (numerics_rev4.ncx2_sf) instead of rev3's multinomial simulation. For a TV departure d from the uniform
   12-cell decision distribution:
     even spread over 12 cells:        lambda = 4 N d^2   (least detectable shape; rev3's convention)
     concentrated on 2 cells:          lambda = 24 N d^2
     per-mode stratified (5 x 12 cells, N/5 decisions each, same departure in every mode): lambda = 4 N d^2, df 55
2. Donor eligibility: Stage 13 shrunk-state D values against each candidate tau, and the probability that the
   preregistered rule (>= k_min of n donors with D >= tau) passes if Stage 15 donors resembled them.
3. Learning-rate sensitivity linked to X12: D recomputed with every learned pseudo-count halved
   (a -> 1 + (a - 1)/2), a crude stand-in for donors that learn from half as many credit events.
Run: python3 -I -B threshold_sensitivity15_rev4.py [repo_root]"""
import json, math, os, random, statistics, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(HERE, "..", "rev3"))
import numerics_rev4 as M
from donor_threshold15 import D   # the preregistered measure itself (committed in 11ea7d6); reused, not audited here

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "../../..")
out = {"marking": "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED", "tau_proposed": 0.147, "tau_status": "PROPOSED"}


def tau_for(power, alpha, N, shape):
    df = 55 if shape == "stratified_5_modes" else 11
    coef = {"even_12": 4.0, "concentrated_2": 24.0, "stratified_5_modes": 4.0}[shape]
    crit = M.chi2_quantile(1 - alpha, df)
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if M.ncx2_sf(crit, df, coef * N * mid * mid) < power:
            lo = mid
        else:
            hi = mid
    return round(0.5 * (lo + hi), 4)


conv = {}
for shape in ("even_12", "concentrated_2", "stratified_5_modes"):
    for alpha in (0.05, 0.01):
        for power in (0.5, 0.8, 0.9):
            conv[f"{shape}|alpha{alpha}|power{power}|N192"] = tau_for(power, alpha, 192, shape)
for N in (96, 144, 288, 384):
    conv[f"even_12|alpha0.05|power0.8|N{N}"] = tau_for(0.8, 0.05, N, "even_12")
out["tau_by_convention"] = conv
vals = sorted(conv.values())
out["tau_range_all_conventions"] = [vals[0], vals[-1]]
plaus = [conv[k] for k in conv if k.endswith("N192") and ("power0.8" in k or "power0.9" in k or "power0.5" in k) and "concentrated" not in k and "alpha0.05" in k]
out["tau_range_alpha0.05_N192_noncentrated"] = [min(plaus), max(plaus)]
out["rev3_tau_reproduced_by_ncx2"] = conv["even_12|alpha0.05|power0.8|N192"]

# ---- 2. Stage 13 descriptive eligibility
B = os.path.join(ROOT, "experiments/stage_13/evidence/main_1fe732d/lineages/phase_b/B13_NONE_ADAPT")


def shrink(meta, s=0.65, cap=18.0):  # same arithmetic as search12.shrink_meta_for_inheritance for the tables D uses
    f = lambda p: [round(max(1.0, min(cap, 1 + s * (p[0] - 1))), 4), round(max(1.0, min(cap, 1 + s * (p[1] - 1))), 4)]
    return {"op": {o: f(v) for o, v in meta["op"].items()},
            "mode_op": {m: {o: f(v) for o, v in t.items()} for m, t in meta["mode_op"].items()},
            "mode_target": {m: {o: f(v) for o, v in t.items()} for m, t in meta["mode_target"].items()}}


def halve(meta):
    return shrink(meta, s=0.5, cap=1e9)


Ds, Dh = [], []
for rep in sorted(os.listdir(B), key=lambda r: int(r[3:])):
    meta = json.load(open(os.path.join(B, rep, "FINAL.json")))["meta"]
    sm = shrink(meta)
    Ds.append(round(D(sm), 4))
    Dh.append(round(D(shrink(halve(meta))), 4))
out["stage13_shrunk_D"] = {"n": len(Ds), "values": Ds, "median": statistics.median(Ds), "min": min(Ds), "max": max(Ds)}
out["stage13_shrunk_D_half_learning"] = {"values": Dh, "median": statistics.median(Dh), "min": min(Dh), "max": max(Dh)}


def kmin(n):
    k = 0
    while M.cp_lower(k, n) < 0.5:
        k += 1
    return k


rng = random.Random(1311)
grid = (0.10, 0.112, 0.125, 0.147, 0.175, 0.20, 0.202, 0.225, 0.25)
elig = {}
for label, vals_ in (("as_measured", Ds), ("half_learning", Dh)):
    rows = {}
    for t in grid:
        share = sum(v >= t for v in vals_) / len(vals_)
        # bootstrap 131 donors from the 32 values (smoothed with N(0, 0.01) jitter), rule: median >= t and count >= k_min
        km = kmin(131); passes = 0; R = 4000
        for _ in range(R):
            s = [rng.choice(vals_) + rng.gauss(0, 0.01) for _ in range(131)]
            c = sum(x >= t for x in s)
            passes += (sorted(s)[65] >= t) and c >= km
        rows[str(t)] = {"share_ge_tau": round(share, 3), "p_rule_passes_bootstrap_n131": round(passes / R, 3)}
    elig[label] = rows
out["eligibility_by_tau"] = elig
out["k_min"] = {str(n): kmin(n) for n in (131, 125, 118, 105, 82)}
out["consequence_if_rule_fails"] = (
    "Part III (H6a-c, H7, H8) is NOT TESTABLE. No Part III verdict is issued, the D distribution and all recipient "
    "outcomes are reported descriptively, and the result may not be re-analysed with a lower tau or a subset of donors.")
out["caveat"] = ("Stage 13 donors learned with single-step proposals only. Stage 15 donors (A1B1C1, zero multi-step credit "
                 "under the X12 default) may learn from fewer credit events; the half_learning rows are a crude bound, not a forecast.")
print(json.dumps(out, indent=1, ensure_ascii=False))
