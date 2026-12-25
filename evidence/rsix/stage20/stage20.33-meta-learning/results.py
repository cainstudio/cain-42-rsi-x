"""Recompute the results in this folder from the raw rows. Standard library only; RESULTS.txt is this output.   python3 -B results.py"""
import json, statistics as S
from pathlib import Path
from analyze import table
from stats import interval, show
HERE = Path(__file__).resolve().parent
load = lambda n: json.loads((HERE / n).read_text())


def tests():
    print("1. FIVE LEARNED LINEAGES AGAINST THE ORIGINAL IMPROVER (campaign A, exploratory). Mean gain in solver quality, 95% interval")
    rows = load("explore-A-test.json")["rows"]
    for title, t in table(rows).items():
        print(f"{title}: {t['variants']} fresh variants, original scores {t['original']:.4f}")
        for arm, i in t["arms"].items():
            print(f"  {arm:22} {show(i)}  n={i['n']} ({i['unit']})" + (f"  each {i['each']}" if "each" in i else ""))
    print("\n   learned minus controls, unit lineage")
    for title, chosen in __import__("analyze").GROUPS.items():
        rs = [r for r in rows if chosen(r)]; each = lambda c: interval([S.fmean(r[f"learn:{i}"] - r[c] for r in rs) for i in range(5)])
        print(f"  {title:18}", "  ".join(f"{c}: {show(each(c))}" for c in ("random search", "original x2 compute", "original x4 compute")))


def self_application():
    rows = load("explore-self.json")["rows"]; score = {(r["x"], r["repeat"]): S.fmean(r["gains"].values()) for r in rows}
    names = list(dict.fromkeys(r["x"] for r in rows)); n = 1 + max(r["repeat"] for r in rows); mean = lambda x: S.fmean(score[x, r] for r in range(n))
    print("\n2. THE IMPROVER SEARCHES FOR A BETTER IMPROVER (exploratory). Value of the improver it finds, over the original")
    for x in names:
        print(f"  steered by {x:18} {show(interval([score[x, r] for r in range(n)]))}")
    print("  learned minus original        ", show(interval([mean(f"learned:{i}") - mean("original") for i in range(5)])), "unit lineage")
    print("  learned minus scrambled       ", show(interval([mean(f"learned:{i}") - mean(f"scrambled:{i}") for i in range(5)])), "unit lineage")
    print("  learned minus random proposals", show(interval([S.fmean(score[f"learned:{i}", r] for i in range(5)) - score["random proposals", r] for r in range(n)])), "unit repeat")


def trial():
    print("\n3. TRIAL RUN, ITS TWO GAINS MEASURED AGAIN ON FRESH VARIANTS (gain over the original)")
    for title, t in table(load("trial/reexamined.json")["rows"]).items():
        print(f"  {title:18}", "  ".join(f"{a}: {show(t['arms'][a])}" for a in ("G2 (refused)", "G3 (adopted)")))


def governed():
    d = load("GENERATIONAL_LINEAGE.json"); print("\n4. RECORDED GOVERNED RUN OF THE ENGINE meta, signed approvals and a witness process on the same machine")
    print("  commit", d["commit"]); print("  approvals signed", d["approvals_signed"], "| ledger check", d["ledger_verifier"]["ok"], "| replay", d["replay"]["ok"], "| exam searches repeated bit for bit", d["replay"]["exam_searches_repeated"])
    for g in d["replay"]["generations"]:
        print(f"  generation {g['generation']}: " + ("adopted" if g["adopted"] else "found one, refused by the exam" if g["found"] else "nothing better found"))


def recursion():
    if (HERE / "explore-recursion.json").exists():
        d = load("explore-recursion.json"); c = d["curves"]; print("\n5. RECURSION: EACH ADOPTED IMPROVER SEARCHES FOR THE NEXT (exploratory), 10 lineages. Gain over the original")
        for g in range(6):
            print(f"  after generation {g + 1}: " + "  ".join(f"{a} {show(interval([x[g] for x in c[a]]))}" for a in c) + "  recursive minus fixed " + show(interval([a[g] - b[g] for a, b in zip(c["recursive"], c["fixed"])])))
        print("  adoptions per lineage", {a: [sum(s["adopted"] for s in r["steps"]) for r in d["rows"] if r["arm"] == a] for a in c})


if __name__ == "__main__":
    tests(); self_application(); trial(); governed(); recursion()
    print("\n6. THE RECURSION RUN REPEATED WITH ALL CONTROL ARMS (exploratory), 16 new lineages. Recomputed by check_arms.py"); __import__("check_arms").report()
