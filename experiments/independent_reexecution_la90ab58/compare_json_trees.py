#!/usr/bin/env python3
"""Compare every JSON artifact under ORIG with its re-executed counterpart under NEW,
ignoring only volatile keys (time/date/path/host). Usage: compare_json_trees.py ORIG NEW"""
import json, os, re, sys
S, N = sys.argv[1], sys.argv[2]
VOL = re.compile(r"time|date|elapsed|wall|path|dir|out|created|host|python|platform", re.I)
def norm(d):
    if isinstance(d, dict): return {k: norm(v) for k, v in d.items() if not VOL.search(k)}
    if isinstance(d, list): return [norm(x) for x in d]
    if isinstance(d, float): return round(d, 10)
    return d
def diff(a, b, p=""):
    if type(a) != type(b): return [p + ": type"]
    if isinstance(a, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b: out.append(p + "/" + k + ": missing on one side"); continue
            out += diff(a[k], b[k], p + "/" + k)
        return out
    if isinstance(a, list):
        if len(a) != len(b): return [p + ": len %d vs %d" % (len(a), len(b))]
        out = []
        for i, (x, y) in enumerate(zip(a, b)): out += diff(x, y, p + "[%d]" % i)
        return out
    return [] if a == b else [p + ": %r vs %r" % (a, b)]
same, tot, rep = 0, 0, []
for root, _, fs in os.walk(S):
    for f in sorted(fs):
        if not f.endswith(".json"): continue
        rel = os.path.relpath(os.path.join(root, f), S)
        if rel.startswith("code/"): continue
        n = os.path.join(N, rel) if os.path.exists(os.path.join(N, rel)) else os.path.join(N, "experiments", rel)
        tot += 1
        if not os.path.exists(n): rep.append(("MISSING", rel, [])); continue
        d = diff(norm(json.load(open(os.path.join(root, f)))), norm(json.load(open(n))))
        if d: rep.append(("DIFF", rel, d[:3]))
        else: same += 1
print("JSON artifacts compared:", tot, "| identical (ignoring time/path fields):", same, "| differing:", len(rep))
for r in sorted(rep): print(*r)
