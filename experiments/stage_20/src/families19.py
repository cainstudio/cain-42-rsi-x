"""Task-family strata. DEV is the only stratum visible to any search. Final strata are drawn from a key that
contains a public randomness-beacon value published after the freeze (see PREREGISTRATION.md)."""
import random
from lib19 import fam, legacy, h64

def _r(rng, a, b): return round(rng.uniform(a, b), 3)
def core(rng, name, n=(12, 40), ratio=(0.5, 2.0), rtype=0, obj=0):
    N = rng.randint(*n); B = max(6, min(128, round(N * rng.uniform(*ratio))))
    b0 = _r(rng, .6, .92); lo0 = _r(rng, 0, .2); m0 = _r(rng, .3, .6)
    return fam(name, n=N, B=B, nbest=rng.randint(1, 3), nmed=rng.randint(0, max(1, N // 5)), rtype=rtype, obj=obj, lo0=lo0, lo1=round(lo0 + rng.uniform(.05, .3), 3),
               b0=b0, b1=round(min(1, b0 + rng.uniform(.02, .2)), 3), m0=m0, m1=round(m0 + rng.uniform(.05, .25), 3), noise=_r(rng, .1, .5),
               scale={0: 1.0, 1: _r(rng, .15, .5), 2: _r(rng, .25, .6), 3: _r(rng, .8, .97)}[rtype])
WM = dict(rtype=3, obj=1)          # wearing arms, scored on mean quality of all pulls: the only bandit type with headroom (development/HEADROOM_RULE.md)
def dev_families():
    rng = random.Random(h64("S19-DEV-FAMILIES-V2")); return [core(rng, f"dev{i}", ratio=(1, 3), **WM) for i in range(24)]
def dev_families_v1():
    """superseded development set (pilots 1 to 3)"""
    out = [legacy(d, B) for d, B in (("REPAIR", 16), ("REPAIR", 32), ("MATH", 20), ("MATH", 36), ("CAUSAL", 16), ("CAUSAL", 32), ("SCHED", 20), ("SCHED", 36), ("ROUTE", 20), ("ROUTE", 36))]
    rng = random.Random(h64("S19-DEV-FAMILIES"))
    return out + [core(rng, f"dev{i}") for i in range(14)]
STRATA = ("T1_near", "T2_size", "T3_budget", "T4_reward", "T5_far")
def final_families(key, stratum, k):
    rng = random.Random(h64("S19-FINAL", key, stratum)); out = []
    for i in range(k):
        nm = f"{stratum}-{i}"
        if stratum == "T1_near": f = core(rng, nm, ratio=(1, 3), **WM)
        elif stratum == "T2_size": f = core(rng, nm, n=(48, 80), ratio=(1, 1.6), **WM)
        elif stratum == "T3_budget": f = core(rng, nm, n=(20, 40), ratio=(.4, .7), **WM) if i % 2 else core(rng, nm, n=(10, 24), ratio=(4, 5), **WM)
        elif stratum == "T4_reward": f = core(rng, nm, **[dict(rtype=0, obj=1, ratio=(1, 3)), dict(rtype=1, obj=1, ratio=(1, 3)), dict(rtype=2, obj=1, ratio=(1, 3)), dict(rtype=3, obj=0, ratio=(1, 3))][i % 4])
        elif i % 2: a = rng.randint(2, 30) / 100; f = fam(nm, cls=1, B=rng.randint(40, 80), lo0=a, lo1=round(a + rng.uniform(.2, .5), 3), b0=.4, b1=_r(rng, .5, .7), scale=_r(rng, 0, .5))
        else: a = _r(rng, 1, 5); m = _r(rng, .1, .4); f = fam(nm, cls=2, n=rng.randint(12, 30), B=0, lo0=a, lo1=round(a + rng.uniform(3, 15), 3), b0=1., b1=_r(rng, 2, 10), m0=m, m1=round(m + rng.uniform(.2, .7), 3))
        out.append(f)
    return out
