#!/usr/bin/env python3
"""Compare the arms of a test. The unit is the lineage: its score is the mean over all variants of a group.  analyze.py TEST.json [baseline]"""
import json, statistics as S, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stats import interval, show
SEEN = ("PACK", "JOBS", "LINK")
GROUPS = {"seen families": lambda r: r["family"] in SEEN and not r["shift"], "held-out families": lambda r: r["family"] not in SEEN, "harder tasks": lambda r: r["shift"]}


def table(rows, baseline="original"):
    arms = {}
    for key in rows[0]:
        if key not in ("family", "shift", "variant", baseline):
            arms.setdefault(key.split(":")[0], []).append(key)
    out = {}
    for title, chosen in GROUPS.items():
        rs = [r for r in rows if chosen(r)]; out[title] = {"variants": len(rs), baseline: round(S.fmean(r[baseline] for r in rs), 4), "arms": {}}
        for arm, keys in arms.items():
            if len(keys) > 1:
                x = [S.fmean(r[k] - r[baseline] for r in rs) for k in keys]; out[title]["arms"][arm] = {"unit": "lineage", **interval(x), "each": [round(v, 4) for v in x]}
            else:
                out[title]["arms"][arm] = {"unit": "variant", **interval([r[keys[0]] - r[baseline] for r in rs])}
    return out


if __name__ == "__main__":
    for title, t in table(json.loads(Path(sys.argv[1]).read_text())["rows"], *sys.argv[2:]).items():
        print(f"== {title}: {t['variants']} variants, baseline {t.get('original', '')}")
        for arm, i in t["arms"].items():
            print(f"  {arm:22} {show(i)} n={i['n']} {i['unit']}", i.get("each", ""))
