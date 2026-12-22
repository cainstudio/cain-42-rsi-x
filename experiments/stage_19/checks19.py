"""Checks that are not contrasts, computed from raw files with fixed rules (bound by hash in the grant).
usage: checks19.py RUN_DIR TRAIN_DIR RECALC_DIR REPRO_JSON OUT.json   (RECALC_DIR holds the recalc_*.json shards; anything missing counts as failure)"""
import hashlib, json, statistics as st, sys; from pathlib import Path
from stats19 import t_ppf; from lineage19 import chain; from novelty19 import classify
def show(t): return t if isinstance(t, str) else repr(t) if isinstance(t, (int, float)) else f"{t[0]}({', '.join(map(show, t[1:]))})"
def ordered(B):
    """every metagen record is immediately preceded by the hypothesis record of the same arm and cycle"""
    return any(b["type"] == "metagen" for b in B) and all(B[i-1]["type"] == "hypothesis" and [B[i-1]["arm"], B[i-1]["gen"]] == [b["arm"], b["gen"]] for i, b in enumerate(B) if b["type"] == "metagen")
def recalc_ok(d, rows, C):
    Q = [json.loads(p.read_text()) for p in sorted(Path(d).glob("recalc_*.json"))]; h = hashlib.sha256(Path(rows).read_bytes()).hexdigest()
    return bool(Q) and all(q["ok"] is True and q["rows_sha256"] == h and q["rescored"] > 0 and q["rescore_mismatches"] == q["contrast_mismatches"] == q["decision_mismatches"] == 0 for q in Q) and sum(q["rescored"] for q in Q) >= C["min_rescored"] and max(q["contrasts_compared"] for q in Q) > 0 and max(q["decisions_compared"] for q in Q) > 0
def main(run, train, recalc, repro, out):
    S = Path(__file__).resolve().parent; C = json.loads((S / "prereg.json").read_text()); fam, G = {}, {}
    for l in open(Path(run) / "rows.jsonl"):
        r = json.loads(l)
        if isinstance(r, dict): fam[r["family"]["name"]] = r["stratum"]
        elif r[0] == "A" and fam[r[2]] in C["strata"][:3]: G.setdefault(r[2], []).append(r[4])
    x = [st.mean(v) for v in G.values()]; m = st.mean(x); h = t_ppf(.995, len(x) - 1) * st.stdev(x) / len(x) ** .5
    F = [next(b for _, b in chain(p) if b["type"] == "final" and b["arm"] == "SELF") for p in sorted(Path(train).glob("train_rep*.jsonl"))]; found = []
    for f in F:
        found.append([{"motif": show(t), **classify(t)} for _, t in f["path"][-1][1]["lib"]])
    A = json.loads((S / "FINAL_ROUND.json").read_text()); tr = all(hashlib.sha256((S / p).read_bytes()).hexdigest() == h2 for p, h2 in A["training_sha256"].items()); L = [b for _, b in chain(Path(run) / "final_ledger.jsonl")]
    rows_ok = L[-1].get("sha256") == hashlib.sha256((Path(run) / "rows.jsonl").read_bytes()).hexdigest(); pre = hashlib.sha256((S / "prereg.json").read_bytes()).hexdigest()
    hdrs = [chain(p)[0][1] for p in sorted(Path(train).glob("train_rep*.jsonl"))] + [L[0]]; R = json.loads(Path(repro).read_text())
    K = {"g0_mean_gain_band": m, "g0_mean_gain_ci99": [m - h, m + h], "first_order_g0_gain_ci99_above_0": m - h > 0, "final_library_per_replicate": found,
         "engine_generated_motif_in_final_genomes": sum(any(x["counts_as_invention"] for x in n) for n in found) * 2 >= len(found),          # rule frozen in novelty19.py
         "adoptions_per_segment_SELF": [[int(json.dumps(f["path"][i]) .split(", ", 1)[1] != json.dumps(f["path"][i - 1]).split(", ", 1)[1]) for i in range(1, 9)] for f in F],
         "limitation_recorded_before_experiment": len(F) == C["replicates"] and all(ordered([b for _, b in chain(p)]) for p in Path(train).glob("train_rep*.jsonl")),
         "protocol_followed": all(x["prereg_sha256"] == pre for x in hdrs) and len(F) == C["replicates"] and tr, "integrity": rows_ok and tr,
         "recalculation": recalc_ok(recalc, Path(run) / "rows.jsonl", C), "reproduction": bool(R.get("pass")), "publication": R.get("publication", False)}
    K["evidence_sha256"] = {str(p): hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in [Path(run) / "rows.jsonl", Path(run) / "final_ledger.jsonl", *sorted(Path(recalc).glob("recalc_*.json")), repro, S / "prereg.json", *sorted(Path(train).glob("train_rep*.jsonl"))]}
    Path(out).write_text(json.dumps(K, indent=1)); print(json.dumps(K, indent=1))
if __name__ == "__main__": main(*sys.argv[1:6])
