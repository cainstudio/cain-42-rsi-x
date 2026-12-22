import sys, json; sys.dont_write_bytecode = True; sys.path[:0] = ["/root/stage19-verify", "/root/stage19-verify/stage20"]
from novelty_second import Judge, BONUS, TREES; import novelty_behaviour_v3 as N
from multiprocessing import Pool
B = json.load(open("/root/stage19-verify/results/novelty_bank_run1.json"))["all"]; C = [(x["group"], x["tree"]) for x in B if x["classify"]]
C += [("must fail", t) for t in (["neg", ["add", "m", "n"]], ["neg", ["add", TREES[0], "n"]], ["sub", ["neg", BONUS], ["mul", "B", "B"]], ["neg", ["neg", ["neg", ["add", "m", "B"]]]])]+[("must pass", t) for t in (["mul", "m", ["sub", "r", "p"]], ["ifpos", ["sub", "r", ["mul", .5, "B"]], ["neg", "p"], ["mul", "m", ["log", "p"]]])]
def one(c): a = Judge(400, 1).classify(c[1]); q = max(N.nearest(c[1])["max_abs_rank_correlation"], N.nearest(c[1], N.QUIET)["max_abs_rank_correlation"]); return c[0], a["distance"], q, max(a["behaviour"], a["quiet_behaviour"]), a["counts"], a["distance"] >= 3 and q < .95, json.dumps(c[1])[:110]
if __name__ == "__main__":
    with Pool(3) as p: R = p.map(one, C, chunksize=1)
    for r in R: print("!!" if r[4] != r[5] else "  ", r[0][:12].ljust(12), "dist", r[1], "rho v3 campaign/second", r[2], r[3], "counts second/campaign", r[4], r[5], r[6])
    bad = [r for r in R if r[0] == "must fail" and (r[4] or r[5]) or r[0] == "must pass" and not (r[4] and r[5])]; print("expectations broken:", len(bad), "| disagreements:", sum(r[4] != r[5] for r in R))
