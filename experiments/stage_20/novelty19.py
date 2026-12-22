"""Frozen novelty rule for engine-found motifs. Distance = ordered tree edit distance (insert, delete, relabel cost 1; numeric constants are one label class)
to the nearest subtree of any program a human or the AI author wrote into the engine: the three start programs and the ten single features.
plus the written-out definitions of the slots sd and ts. A motif counts only if BOTH hold: distance >= 3, and the largest |Spearman| rank agreement with any seeded
expression over simulated decisions (novelty_behaviour.py, fixed seed) is below 0.95, both as is and with the random slots switched off (u = 0.5, ts = m). The second condition removes seeded code padded with no-ops or noise. Complete definition: docs/NOVELTY_SPEC.md. Not detected: blends of two seeds, so every counted motif is published as a tree. 0.95 is a judgement, fixed before any campaign motif existed.
class: distance 0 = COPY; otherwise N1 (variant or recombination, does not count as invention) or, if both hold, N2 candidate, which becomes N2 only if both library ablations are SUPPORTED."""
from novelty_behaviour import nearest, QUIET
from functools import lru_cache
UCB = ["add", "m", ["sqrt", ["div", ["log", "t"], ["add", "p", 1.0]]]]; SEEDS = ["m", UCB, 0.0, "p", "w", "t", "r", "B", "n", "u", "ts", "sd", ["sqrt", ["div", ["mul", "m", ["sub", 1.0, "m"]], ["add", "p", 1.0]]], ["add", "m", ["mul", ["sqrt", ["div", ["mul", "m", ["sub", 1.0, "m"]], ["add", "p", 3.0]]], "u"]]]; MIN_DIST = 3; MAX_RHO = .95
def tup(t): return ("#", ()) if isinstance(t, (int, float)) else (t, ()) if isinstance(t, str) else (t[0], tuple(tup(x) for x in t[1:]))
def subtrees(t): return [t] + [s for c in t[1] for s in subtrees(c)]
def size(t): return 1 + sum(size(c) for c in t[1])
@lru_cache(None)
def fd(A, B):
    """forest edit distance, plain recursion on the rightmost trees"""
    if not A and not B: return 0
    if not A: return sum(map(size, B))
    if not B: return sum(map(size, A))
    a, b = A[-1], B[-1]
    return min(fd(A[:-1] + a[1], B) + 1, fd(A, B[:-1] + b[1]) + 1, fd(A[:-1], B[:-1]) + fd(a[1], b[1]) + (a[0] != b[0]))
REF = {s for x in SEEDS for s in subtrees(tup(x))}
def distance(t): return min(fd((tup(t),), (r,)) for r in REF)
def classify(t):
    d = distance(t); b = nearest(t); q = nearest(t, QUIET); b = {**b, "quiet_rank_correlation": q["max_abs_rank_correlation"], "quiet_nearest_seed": q["nearest_seed"]}; rho = max(b["max_abs_rank_correlation"], b["quiet_rank_correlation"]); b["borderline"] = abs(rho - MAX_RHO) < .01; new = d >= MIN_DIST and rho < MAX_RHO
    return {"distance_to_seeded_code": d, **b, "class": "COPY" if d == 0 else "N2 candidate" if new else "N1", "counts_as_invention": new}
def counts(t):
    """the same yes/no answer as classify(t)["counts_as_invention"], stopping at the first condition that fails"""
    return distance(t) >= MIN_DIST and nearest(t, QUIET)["max_abs_rank_correlation"] < MAX_RHO and nearest(t)["max_abs_rank_correlation"] < MAX_RHO
if __name__ == "__main__":
    P1 = ["add", "p", 1.0]
    T = [(["sqrt", ["div", ["log", "t"], P1]], False), (["sqrt", ["div", "m", P1]], False), (["add", "m", "sd"], False), ("m", False), (["add", ["mul", "m", 1.0], ["sqrt", ["div", ["log", ["add", "t", 0.0]], P1]]], False),
         (["sqrt", ["div", ["mul", "m", ["sub", 1.0, "m"]], P1]], False), (["div", "B", "r"], False), (["add", UCB, ["mul", .5, "u"]], False), (["add", UCB, ["mul", 2.0, "u"]], False), (["mul", UCB[2], ["add", 1.0, "u"]], False), (["mul", "m", ["sub", "r", "p"]], None), (["add", "m", ["min", ["max", "sd", .2336], ["max", .1706, "sd"]]], None)]
    for t, e in T: c = classify(t); print(t, c); assert e is None or c["counts_as_invention"] == e, t
    print("self-test ok")
