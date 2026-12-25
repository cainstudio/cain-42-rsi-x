"""Recompute the result of explore-arms.json from its raw rows. Shares no code with recursion_arms.py and runs no search.   python3 -B check_arms.py"""
import json, math
from pathlib import Path
D = json.loads((Path(__file__).resolve().parent / "explore-arms.json").read_text()); T15 = 2.1314495  # Student's t, 15 degrees of freedom, 95%
LINEAGES, ARMS = range(D["lineages"]), D["arms"]
steps = {(r["arm"], r["lineage"]): r["steps"] for r in D["rows"]}
assert len(steps) == len(D["rows"]) == len(ARMS) * len(LINEAGES) == 96 and D["lineages"] == 16 and all([s["generation"] for s in v] == list(range(1, 7)) for v in steps.values())


def line(xs):
    m = math.fsum(xs) / len(xs); h = T15 * math.sqrt(math.fsum((x - m) ** 2 for x in xs) / (len(xs) - 1) / len(xs)); return round(m, 6), round(m - h, 6), round(m + h, 6)


def text(i): return f"{i[0]:+.4f} [{i[1]:+.4f}, {i[2]:+.4f}]"


def mean(xs): xs = list(xs); return math.fsum(xs) / len(xs)


def solving(who, lineage):
    return mean(a["quality"][who] - a["quality"]["original"] for a in D["A"] if a["lineage"] == lineage)


# ancestry: what a generation keeps is its candidate if it was adopted, else what was there before
for (arm, n), ss in steps.items():
    before = "original"
    for s in ss:
        kept = s["policy"]["id"]; assert s["adopted"] == (s["exam"].get("reason") == "eligible") if s.get("exam") else not s["adopted"]
        assert kept == s["candidate"] if s["adopted"] else before == "original" or kept == before, (arm, n, s["generation"])
        before = kept if s["adopted"] else before
last = {k: (v[-1]["policy"]["id"] if any(s["adopted"] for s in v) else "original") for k, v in steps.items()}
A = {arm: [solving(last[arm, n], n) for n in LINEAGES] for arm in ARMS}; compute = {w: [solving(w, n) for n in LINEAGES] for w in ("original x2 compute", "original x4 compute")}
minus = lambda x, y: [a - b for a, b in zip(x, y)]


def report():
    print("A. gain over the original after generation 6, 16 lineages"); [print(f"  {a:20}", text(line(x))) for a, x in {**A, **compute}.items()]
    print("   recursive minus"); [print(f"  {a:20}", text(line(minus(A["recursive"], x)))) for a, x in {**A, **compute}.items() if a != "recursive"]
    d = line(minus(A["recursive"], A["fixed"])); r = line(minus(A["recursive"], A["random"]))
    print("\nRULE FIXED BEFORE THE RUN"); print("  recursive minus fixed, whole interval above 0:", "met" if d[1] > 0 else "NOT MET"); print("  recursive minus random, whole interval above 0:", "met" if r[1] > 0 else "NOT MET")
    gain = lambda who, n: mean(b["gain"] for b in D["B"] if b["lineage"] == n and b["policy"] == who); who = sorted({b["policy"] for b in D["B"] if not b["policy"].startswith("policy_")}); print("\nB. value of the improver found from the original start; reference searches:", who)
    b = {a: [gain(last[a, n], n) for n in LINEAGES] for a in ("recursive", "fixed")}; o = [gain("original", n) for n in LINEAGES]
    for a in b: print(f"  {a} last generation minus original", text(line(minus(b[a], o))))
    print("  recursive minus fixed", text(line(minus(b["recursive"], b["fixed"]))))
    for w in who:
        if w != "original": g = line(minus(b["recursive"], [gain(w, n) for n in LINEAGES])); print(f"  recursive minus {w}", text(g), "met" if g[1] > 0 else "NOT MET")


if __name__ == "__main__":
    report()
