"""EXPLORATORY, after the fact: what did the 'guided' arm of the Campaign 4 pilot really do?
Rebuilds every proposed policy from the pilot's own random streams. Executes no candidate and changes no pilot file.
usage: python3 -B diagnose.py   (from the repository root)
"""
import json, random, statistics as st, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from improver.policy_search.space import mutate_guided, policy_fingerprint, random_policy
from improver.self_modification.self_modify import DEFAULT_POLICY
import copy
SALT = "RSIX-C4-DEV-2026-12-20"
pilot = json.loads((ROOT / "experiments/campaign4_dev/dev_pilot_results.json").read_text())
base = copy.deepcopy(DEFAULT_POLICY); base["id"] = "policy_g0"
base.setdefault("operator_weights", {}).setdefault("compose_hybrid", 0.7)
KNOBS = ("invention_quota", "accept_margin", "selection_ucb_c")

def guided(t):
    rng, out, seen, tries = random.Random(f"{SALT}_trial{t}_guided"), [], set(), 0
    while len(out) < 8 and tries < 40:
        tries += 1
        p = mutate_guided(rng, base, f"guided_c{len(out)}", None)  # None: no score exists yet at this point
        if policy_fingerprint(p) not in seen:
            seen.add(policy_fingerprint(p)); out.append(p)
    return out

def rand(t):
    rng = random.Random(f"{SALT}_trial{t}_rand")
    return [random_policy(rng, base, f"rand_c{i}") for i in range(8)]

match, rows, spread = 0, [], {"random": [], "guided": []}
for trial in pilot["trials"]:
    t = trial["trial"]
    arms = {"random": rand(t), "guided": guided(t)}
    recorded = set(trial["guided"]["knob_credits"])
    match += recorded == {k for p in arms["guided"] for k in p["mutated_knobs"]}
    for arm, policies in arms.items():
        spread[arm] += [p["invention_quota"] for p in policies]
        chosen = next(p for p in policies if p["id"] == trial[arm]["selected"])
        rows.append((arm, chosen, trial[arm]))
print(f"baseline invention_quota {base['invention_quota']}")
print(f"trials whose recorded knobs equal those proposed WITHOUT any credit: {match} of {len(pilot['trials'])}")
for arm in spread:
    mine = [r for r in rows if r[0] == arm]
    m = lambda k: st.fmean(r[2][k] for r in mine)
    print(f"{arm}: quota proposed mean {st.fmean(spread[arm]):.2f} range {min(spread[arm])}-{max(spread[arm])}; selected {sorted(r[1]['invention_quota'] for r in mine)}")
    print(f"   screen {m('screen_mean'):.4f} -> confirm {m('confirm_mean'):.4f} -> shared holdout {m('hold_mean'):.4f}")
def corr(xs, ys):
    return st.correlation(xs, ys)
for score in ("screen_mean", "confirm_mean", "hold_mean"):
    print(score, "correlation with", {k: round(corr([r[1][k] for r in rows], [r[2][score] for r in rows]), 2) for k in KNOBS}, "(20 selected policies)")
