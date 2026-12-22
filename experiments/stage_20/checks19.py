"""Checks that are not contrasts, computed from raw files with fixed rules (bound by hash in the grant).
usage: checks19.py RUN_DIR TRAIN_DIR RECALC_DIR REPRO_JSON OUT.json BLIND_RESCORE.json   (RECALC_DIR holds the recalc_*.json shards; anything missing counts as failure)"""
import hashlib, json, statistics as st, sys; from pathlib import Path
from stats19 import t_ppf; from lineage19 import chain; from novelty19 import classify
sys.path.insert(0, str(Path(__file__).resolve().parent / "independent/second_validation")); from novelty_second import Judge
def show(t): return t if isinstance(t, str) else repr(t) if isinstance(t, (int, float)) else f"{t[0]}({', '.join(map(show, t[1:]))})"
def ordered(B):
    """every metagen record is immediately preceded by the hypothesis record of the same arm and cycle"""
    return any(b["type"] == "metagen" for b in B) and all(B[i-1]["type"] == "hypothesis" and [B[i-1]["arm"], B[i-1]["gen"]] == [b["arm"], b["gen"]] for i, b in enumerate(B) if b["type"] == "metagen")
def recalc_ok(d, rows, C):
    Q = [json.loads(p.read_text()) for p in sorted(Path(d).glob("recalc_*.json"))]; h = hashlib.sha256(Path(rows).read_bytes()).hexdigest()
    return bool(Q) and all(q["ok"] is True and q["rows_sha256"] == h and q["rescored"] > 0 and q["rescore_mismatches"] == q["contrast_mismatches"] == q["decision_mismatches"] == 0 for q in Q) and sum(q["rescored"] for q in Q) >= C["min_rescored"] and max(q["contrasts_compared"] for q in Q) > 0 and max(q["decisions_compared"] for q in Q) > 0
def blind_ok(p, rows):
    """every row re-scored by the blind scorer, none different"""
    q = json.loads(Path(p).read_text()) if Path(p).is_file() else {}; return q.get("rows_sha256") == hashlib.sha256(Path(rows).read_bytes()).hexdigest() and q.get("rows_total", 0) > 0 and q.get("rows_checked") == q.get("rows_total") and q.get("mismatches") == 0 and q.get("rows_breaking_shared_seed_design") == 0
def compute_ok(rows, F, C, mult):
    """no lineage used more solver runs than its registered budget, no training run more than T"""
    if any(v != C["budget_multiple"].get(a, 1) for a, v in mult.items()): return False          # the allowed multiples come from the frozen protocol, not from the run folder
    n = 0
    for l in open(rows):
        r = json.loads(l)
        if isinstance(r, list): n += 1; assert r[0] in mult, r[0]
        if isinstance(r, list) and not (all(isinstance(r[i], (int, float)) for i in (4, 5, 6)) and 0 < r[5] <= C["lineage_budget"] * mult[r[0]] and r[6] > 0): return False
    return n > 0 and bool(F) and all(0 < b["used"] <= C["T"] and 0 < b["runs"] <= b["used"] * C["lineage_budget"] and b["ops"] > 0 for b in F)
def salt_ok(train, C, pre_bytes):
    """every training ledger used the salt derived from the beacon round named in the frozen protocol"""
    sys.path.insert(0, str(Path(__file__).resolve().parent / "beacon")); from run19 import train_salt; p = Path(train) / "train_beacon.json"; L = sorted(Path(train).glob("train_rep*.jsonl"))
    if not p.is_file() or not L: return False
    try: s = train_salt(json.loads(p.read_text()), C, pre_bytes)
    except (SystemExit, KeyError, ValueError): return False
    return all(chain(q)[0][1].get("train_salt") == s for q in L)
def beacons_ok(train, run, C, A, pre_sha, key):
    """threshold signatures of the drand network on both random values (needs py_ecc; without it the check fails, it is never skipped), and the key of the held-out families follows from the second one"""
    sys.path.insert(0, str(Path(__file__).resolve().parent / "beacon"))
    try:
        from drand19 import check_bls, check_hash; a, b = (json.loads((Path(d) / n).read_text()) for d, n in ((train, "train_beacon.json"), (run, "beacon.json")))
        return a["round"] == C["train_round"] and b["round"] == A["round"] and all(check_hash(z) and check_bls(z) for z in (a, b)) and key == hashlib.sha256(bytes.fromhex(b["randomness"]) + bytes.fromhex(pre_sha)).hexdigest()
    except Exception as e: print("beacon check failed:", repr(e)[:200]); return False
def failed_ok(p):
    """a kept failed ledger must be a real one: header, unbroken chain up to a possibly cut last line, and no completed run"""
    X_ = [l for l in p.read_text().split("\n") if l]; prev = "GENESIS"; n = 0
    for i, l in enumerate(X_):
        try: r = json.loads(l)
        except ValueError: return n > 0 and i == len(X_) - 1
        b = r["body"]
        if b["prev"] != prev or hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest() != r["hash"] or (n == 0) != (b["type"] == "header"): return False
        if b["type"] == "rows" or (b["type"] == "final" and b.get("arm") == "NONMETA"): return False          # it had finished: a completed run was put aside
        prev = r["hash"]; n += 1
    return n > 0
def gate_ok(p, g0=None):
    """a genome enters the next cycle only if it won the acceptance gate of this one: adopted = the gate entry with the highest positive lower bound; nothing adopted = nothing passed; the next parent is exactly that genome"""
    P = {}; g0 = g0 or json.loads((Path(__file__).resolve().parent / "prereg.json").read_text())["g0_sha16"]; B_ = [b for _, b in chain(p)]
    fin = next((b for b in B_ if b["type"] == "final" and b.get("arm") == "SELF"), None); half = next((b["parent_sha256_16"] for b in B_ if fin and b["type"] == "hypothesis" and b["arm"] == "SELF" and b["used"] == fin["path"][4][0]), None)          # SELF's improver at half of its budget
    for b in B_:
        k = (b.get("arm"), b.get("rep"))
        if b["type"] == "hypothesis" and k not in P and b["parent_sha256_16"] != (half if b["arm"].startswith("NEXT_") else g0): return False          # every lineage starts where the design says
        if b["type"] == "hypothesis":
            if k in P and P[k] is not None and b["parent_sha256_16"] != P[k]: return False
            P[k] = b["parent_sha256_16"]
        if b["type"] == "metagen":
            top = max(b["gates"], key=lambda g: g["lb"]) if b["gates"] else None; won = top is not None and top["lb"] > 0
            if won != (b["adopted"] is not None): return False
            if won:
                x = next(g for g in b["gates"] if g["cand"] == b["adopted"])
                if x["lb"] != top["lb"]: return False
                if b["arm"] != "noLineage": P[k] = b["candidates"][b["adopted"]]["genome"]          # noLineage restarts from G0 every cycle by definition
    return bool(P)
def receipts_ok(S, run, train, C):
    """governor20.audit on both logs: every batch and every inheritance had its own valid receipt, nothing was approved that is not published, ledgers contain the heads fixed while they were written"""
    import governor20 as V, run19
    try:
        g = hashlib.sha256((S / "grant.json").read_bytes()).hexdigest(); p = hashlib.sha256((S / "governor20.py").read_bytes()).hexdigest(); ver = run19.signature_check(); f = []
        for want, ph in ((json.loads((S / "FINAL_ROUND.json").read_text())["governor_train_sha256"], "train"), (json.loads((S / "FINAL_GOVERNOR.json").read_text())["governor_final_sha256"], "final")):          # both published before anything was scored with them
            if want != hashlib.sha256((S / f"results/governor/governor_{ph}.jsonl").read_bytes()).hexdigest(): f.append(f"governor log ({ph}) differs from its published hash")
        for ph, led in (("train", {q.stem: [q, *sorted(Path(train).glob(f"failed_*{q.stem}*"))] for q in sorted(Path(train).glob("train_rep*.jsonl"))}), ("final", {"final_ledger": [Path(run) / "final_ledger.jsonl", *sorted(Path(run).glob("failed_*final_ledger*"))]})): f += V.audit(S / f"results/governor/governor_{ph}.jsonl", led, C, ver, {"policy_sha256": p, "grant_sha256": g, "phase": ph})
    except (SystemExit, OSError, ValueError, KeyError) as e: f = [repr(e)[:200]]
    if f: print("receipt faults:", f[:8])
    return not f
def bound_ok(S, L0):
    """after the run: grant signature still valid, the ledgers name this grant, and every bound file (evaluator, statistics, verdict rules) is byte-identical to the authorised one"""
    import run19; from run19 import BOUND; ed25519_verify = run19.signature_check()
    if run19.planted(S): return False
    try: G = json.loads((S / "grant.json").read_text()); C = json.loads((S / "prereg.json").read_text())
    except (OSError, ValueError): return False
    return ed25519_verify(bytes.fromhex(C["grant_pubkey"]), json.dumps(G["body"], sort_keys=True, separators=(",", ":")).encode(), bytes.fromhex(G["sig"])) and all(h.get("grant_sha256") == hashlib.sha256((S / "grant.json").read_bytes()).hexdigest() for h in L0) and all(G["body"]["sha256"].get(q) == hashlib.sha256((S / q).read_bytes()).hexdigest() for q in BOUND)
def attempts_ok(d, names):
    """each expected ledger was completed exactly once with the published hash; every other start has a kept failed ledger"""
    d = Path(d); p = d / "attempts.jsonl"
    if not p.is_file(): return False
    B = [b for _, b in chain(p)]; st_ = [b["what"] for b in B if b["event"] == "start"]; en = {}
    for b in B:
        if b["event"] == "end":
            if b["what"] in en: return False
            en[b["what"]] = b["sha256"]
    return set(st_) == set(names) == set(en) and all((d / f"{n}.jsonl").is_file() and hashlib.sha256((d / f"{n}.jsonl").read_bytes()).hexdigest() == h for n, h in en.items()) and all(len(list(d.glob(f"failed_{n}_*.jsonl"))) == st_.count(n) - 1 for n in names) and all(failed_ok(q) for q in d.glob("failed_*.jsonl"))
def repro_ok(R, C):
    """every training replicate and two families per stratum were re-executed and found identical; the summary flag alone is not enough"""
    Z = R.get("pieces") or {}; return R.get("pass") is True and all((Z.get(f"train_rep{r}") or {}).get("identical") is True for r in range(C["replicates"])) and sum(k.startswith("family_") for k in Z) == 2 * len(C["strata"]) and all(z and z["identical"] is True and z["compared"] > 0 for z in Z.values())
def main(run, train, recalc, repro, out, blind="missing"):
    S = Path(__file__).resolve().parent; C = json.loads((S / "prereg.json").read_text()); fam, G = {}, {}
    for l in open(Path(run) / "rows.jsonl"):
        r = json.loads(l)
        if isinstance(r, dict): fam[r["family"]["name"]] = r["stratum"]
        elif r[0] == "A" and fam[r[2]] in C["strata"][:3]: G.setdefault(r[2], []).append(r[4])
    x = [st.mean(v) for v in G.values()]; m = st.mean(x); h = t_ppf(.995, len(x) - 1) * st.stdev(x) / len(x) ** .5
    J = Judge(400, 1); F = [next(b for _, b in chain(p) if b["type"] == "final" and b["arm"] == "SELF") for p in sorted(Path(train).glob("train_rep*.jsonl"))]; found = []
    for f in F:
        found.append([{"motif": show(t), **(c := classify(t)), "second_implementation": (z := J.classify(t)), "counts_in_both": bool(c["counts_as_invention"] and z["counts"])} for _, t in f["path"][-1][1]["lib"]])          # near the .95 limit the two implementations can differ by sampling error: a motif counts only if both accept it
    A = json.loads((S / "FINAL_ROUND.json").read_text()); tr = all(hashlib.sha256((S / p).read_bytes()).hexdigest() == h2 for p, h2 in A["training_sha256"].items()); L = [b for _, b in chain(Path(run) / "final_ledger.jsonl")]
    rows_ok = L[-1].get("sha256") == hashlib.sha256((Path(run) / "rows.jsonl").read_bytes()).hexdigest(); pre = hashlib.sha256((S / "prereg.json").read_bytes()).hexdigest()
    hdrs = [chain(p)[0][1] for p in sorted(Path(train).glob("train_rep*.jsonl"))] + [L[0]]; R = json.loads(Path(repro).read_text())
    K = {"g0_mean_gain_band": m, "g0_mean_gain_ci99": [m - h, m + h], "first_order_g0_gain_ci99_above_0": m - h > 0, "final_library_per_replicate": found,
         "engine_generated_motif_in_final_genomes": sum(any(x["counts_in_both"] for x in n) for n in found) * 2 >= len(found),          # rule frozen in novelty19.py
         "adoptions_per_segment_SELF": [[int(json.dumps(f["path"][i]) .split(", ", 1)[1] != json.dumps(f["path"][i - 1]).split(", ", 1)[1]) for i in range(1, 9)] for f in F],
         "limitation_recorded_before_experiment": len(F) == C["replicates"] and all(ordered([b for _, b in chain(p)]) for p in Path(train).glob("train_rep*.jsonl")),
         "beacon_signatures_valid": (bo := beacons_ok(train, run, C, A, pre, L[0].get("key"))), "protocol_followed": bo and all(x["prereg_sha256"] == pre for x in hdrs) and len(F) == C["replicates"] and tr, "compute_within_budget": (cb := compute_ok(Path(run) / "rows.jsonl", [b for p in sorted(Path(train).glob("train_rep*.jsonl")) for _, b in chain(p) if b["type"] == "final" and "used" in b], C, {a["arm"]: a["budget_multiple"] for a in json.loads((Path(run) / "arms.json").read_text())})), "every_attempt_accounted_for": (at := attempts_ok(train, [f"train_rep{r}" for r in range(C["replicates"])]) and attempts_ok(run, ["final_ledger"]) and A.get("attempts_sha256") == hashlib.sha256((Path(train) / "attempts.jsonl").read_bytes()).hexdigest()), "training_salt_from_frozen_beacon_round": (so := salt_ok(train, C, (S / "prereg.json").read_bytes())), "inheritance_only_through_the_gate": (gk := all(gate_ok(p) for p in Path(train).glob("train_rep*.jsonl"))), "authorised_files_unchanged_after_the_run": (bk := bound_ok(S, hdrs)), "every_action_had_its_receipt": (rk := receipts_ok(S, run, train, C)), "integrity": rk and rows_ok and tr and cb and at and so and gk and bk,
         "every_row_rescored_by_blind_scorer": blind_ok(blind, Path(run) / "rows.jsonl"), "recalculation": recalc_ok(recalc, Path(run) / "rows.jsonl", C) and blind_ok(blind, Path(run) / "rows.jsonl"), "reproduction": repro_ok(R, C), "publication": R.get("publication", False)}
    K["evidence_sha256"] = {str(p): hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in [*([blind] if Path(blind).is_file() else []), Path(run) / "rows.jsonl", Path(run) / "final_ledger.jsonl", *sorted(Path(recalc).glob("recalc_*.json")), repro, S / "prereg.json", *sorted(Path(train).glob("train_rep*.jsonl"))]}
    Path(out).write_text(json.dumps(K, indent=1)); print(json.dumps(K, indent=1))
if __name__ == "__main__": main(*sys.argv[1:7])
