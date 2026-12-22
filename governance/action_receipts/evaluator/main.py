"""Frozen evaluator of the demonstration: how close are the program's outputs to the square roots of 1..50? Score 1 = exact."""
import json, math
try:
    v = json.load(open("/input")); assert isinstance(v, list) and len(v) == 50 and all(type(x) in (int, float) and abs(x) < 1e6 for x in v)
    s = 1 - sum(abs(x - math.sqrt(i + 1)) for i, x in enumerate(v)) / 50
except Exception: s = None
print(json.dumps({"score": s}))
