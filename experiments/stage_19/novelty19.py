"""Frozen novelty rule for engine-found motifs. Distance = ordered tree edit distance (insert, delete, relabel cost 1; numeric constants are one label class)
to the nearest subtree of any program a human or the AI author wrote into the engine: the three start programs and the ten single features.
class: distance 0 = COPY (never counts); 1-2 = N1 (variant or recombination of seeded parts, does not count as invention); >= 3 = N2 candidate, which becomes N2 only if both library ablations are SUPPORTED."""
from functools import lru_cache
UCB = ["add", "m", ["sqrt", ["div", ["log", "t"], ["add", "p", 1.0]]]]; SEEDS = ["m", UCB, 0.0, "p", "w", "t", "r", "B", "n", "u", "ts", "sd"]; MIN_DIST = 3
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
def classify(t): d = distance(t); return {"distance_to_seeded_code": d, "class": "COPY" if d == 0 else "N1" if d < MIN_DIST else "N2 candidate", "counts_as_invention": d >= MIN_DIST}
if __name__ == "__main__":
    T = [(["sqrt", ["div", ["log", "t"], ["add", "p", 1.0]]], 0), (["sqrt", ["div", "m", ["add", "p", 1.0]]], 2), (["add", "m", "sd"], 2), ("m", 0), (["add", "m", ["min", ["max", "sd", .2336], ["max", .1706, "sd"]]], None)]
    for t, e in T: d = distance(t); print(t, classify(t)); assert e is None or d == e, (t, d, e)
    print("self-test ok")
