"""Verdict by COMPARISON_RULE.md. usage: python3 analyze.py lineages.json"""
import json, math, statistics, sys
data = json.load(open(sys.argv[1]))
exam, small = ([d[a] for d in data.values()] for a in ("exam", "small gate"))
def interval(x):
    half = 2.0687 * statistics.stdev(x) / math.sqrt(len(x))
    return statistics.fmean(x), statistics.fmean(x) - half, statistics.fmean(x) + half
if len(data) != 24:
    raise SystemExit("the rule asks for 24 lineages")
for name, arm in (("exam", exam), ("small gate", small)):
    print(f"{name:11}", "quality G0..G6:", [round(statistics.fmean(a["quality"][g] for a in arm), 4) for g in range(7)])
    late = [x for a in arm for x in a["adoptions"] if x[0] > 1]
    print(f"{name:11}", "adoptions:", sum(len(a["adoptions"]) for a in arm), "| after G1:", len(late), "of which lower quality:", sum(q < p for _, p, q in late))
m, low, high = interval([a["quality"][6] - a["quality"][1] for a in exam])
print(f"PRIMARY exam minus frozen at G6: {m:+.4f} [{low:+.4f}, {high:+.4f}] ->", "SHOWN" + (", but too small to matter" if m < .01 else "") if low > 0 else "NOT SHOWN")
print("secondary exam minus small gate at G6: %+.4f [%+.4f, %+.4f]" % interval([a["quality"][6] - b["quality"][6] for a, b in zip(exam, small)]))
