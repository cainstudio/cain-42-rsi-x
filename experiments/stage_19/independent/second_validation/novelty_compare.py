"""Compare the second implementation with the campaign's novelty19.py on a case bank. usage: novelty_compare.py STAGE19_DIR OUT.json [LEDGER...]"""
import sys, json, glob; sys.dont_write_bytecode = True; from pathlib import Path; H = str(Path(__file__).resolve().parent)
sys.path[:0] = [H]; from novelty_second import Judge, BONUS, distance
sys.path[:0] = [sys.argv[1]]; import novelty19 as N19
U = ["add", "m", BONUS]; Z = ["sub", "t", "t"]
CASES = [("copy", "ucb exact", U), ("copy", "bonus exact", BONUS), ("copy", "slot", "sd"),
 ("renamed", "sd slot written out", ["sqrt", ["div", ["mul", "m", ["sub", 1.0, "m"]], ["add", "p", 1.0]]]), ("renamed", "mean rebuilt from w and p", ["div", ["add", "w", 1.0], ["add", "p", 2.0]]), ("renamed", "ucb, mean rebuilt from w and p", ["add", ["div", ["add", "w", 1.0], ["add", "p", 2.0]], BONUS]), ("renamed", "ucb, t written as B-r+1", ["add", "m", ["sqrt", ["div", ["log", ["add", ["sub", "B", "r"], 1.0]], ["add", "p", 1.0]]]]),
 ("padding", "ucb with *1 and +0", ["add", ["mul", "m", 1.0], ["sqrt", ["div", ["log", ["add", "t", 0.0]], ["add", "p", 1.0]]]]), ("padding", "ucb + (t-t) twice", ["add", ["add", U, Z], Z]), ("padding", "double negation", ["neg", ["neg", ["add", U, 0.0]]]), ("padding", "ifpos(B, ucb, w)", ["ifpos", "B", U, "w"]),
 ("reorder", "bonus + m", ["add", BONUS, "m"]), ("reorder", "(1+p) and swapped", ["add", ["sqrt", ["div", ["log", "t"], ["add", 1.0, "p"]]], "m"]), ("reorder", "monotone: 3*ucb+n", ["add", ["mul", 3.0, U], "n"]), ("reorder", "inverse and negated", ["neg", ["inv", U]]),
 ("genuine", "m*(r-p)", ["mul", "m", ["sub", "r", "p"]]), ("genuine", "w-p*p/r", ["sub", "w", ["div", ["mul", "p", "p"], "r"]]), ("genuine", "explore then commit", ["ifpos", ["sub", "r", ["mul", 0.5, "B"]], ["neg", "p"], ["mul", "m", ["log", "p"]]]),
 ("adversarial", "ucb + 0.5*u (noise)", ["add", U, ["mul", 0.5, "u"]]), ("adversarial", "ucb + 2*u (noise)", ["add", U, ["mul", 2.0, "u"]]), ("adversarial", "m + 1*u (noise)", ["add", "m", ["mul", 1.0, ["mul", "u", 1.0]]]), ("adversarial", "ucb*(1+u) (noise)", ["mul", U, ["add", 1.0, "u"]]), ("adversarial", "ts and ucb mixed", ["add", U, ["mul", 2.0, "ts"]]), ("adversarial", "constant", ["add", 1.0, ["mul", 2.0, ["add", 1.0, 1.0]]])]
seen = set()
for p in sys.argv[3:]:
    for l in open(p):
        b = json.loads(l)["body"]
        if b["type"] == "final" and b["arm"] != "NONMETA":
            for _, t in b["path"][8][1]["lib"]:
                if json.dumps(t) not in seen: seen.add(json.dumps(t)); CASES.append(("pilot motif", f"{b['arm']} rep {b['rep']}", t))
J = [Judge(400, s) for s in (1, 2, 3)]; out = []; bad = 0
for g, n, t in CASES:
    a = [j.classify(t) for j in J]; z = N19.classify(t); cz = z["counts_as_invention"]; ca = [x["counts"] for x in a]; r = {"group": g, "case": n, "tree": t, "second": a, "campaign": z, "flags_agree": len({*ca, cz}) == 1, "distance_agree": a[0]["distance"] == z["distance_to_seeded_code"]}; out.append(r); bad += not (r["flags_agree"] and r["distance_agree"])
    print(f"{'  ' if r['flags_agree'] and r['distance_agree'] else '!!'} {g:12s} {n:32s} dist {a[0]['distance']}/{z['distance_to_seeded_code']} rho {'/'.join(str(x['behaviour']) for x in a)} campaign {z.get('max_abs_rank_correlation', '-')} counts {ca[0]}/{cz} | quiet {a[0]["quiet_behaviour"]} {a[0]["quiet_nearest"]}")
Path(sys.argv[2]).write_text(json.dumps({"cases": len(out), "disagreements": bad, "results": out}, indent=1)); print(len(out), "cases,", bad, "disagreements")
