"""Stage 20 campaign runner.  NO AUTHORIZATION -> NO EXECUTION.
  run19.py train OUT REP [REP..]   meta-search (SELF, FROZEN, NONMETA) on development families only
  run19.py final OUT ROUND         held-out evaluation; the families do not exist until drand round ROUND is published
Refuses unless grant.json is signed, unexpired, and bound to the exact preregistration and source hashes."""
import hashlib, json, os, sys, time; from pathlib import Path
S = Path(__file__).resolve().parent; sys.path[:0] = [str(S / "src"), str(S / "beacon"), str(S)]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
BOUND = ["auth12.py", "isolated.sh", "postrun.py", "reproduce19.py", "independent/second_validation/verify_campaign.py", "independent/second_validation/verify_closure.py", "development/H3_TUNING.json", "development/H3_RULE.md", "development/tune_h3.py", "independent/second_validation/score_rows.py", "independent/second_validation/scorer.c", "PREREGISTRATION.md", "STATISTICS.md", "SPEC.md", "docs/INVENTION_REGISTRY.md", "docs/NOVELTY_SPEC.md", "prereg.json", "registry.py", "stats19.py", "closure19.py", "matrix20.py", "checks19.py", "novelty19.py", "novelty_behaviour.py", "independent/second_validation/novelty_second.py", "lineage19.py", "run19.py", "src/rsi19.c", "src/lib19.py", "src/families19.py", "src/meta19.py", "src/control19.py", "src/eval19.py", "analysis19.py", "independent/indep19.py", "independent/recalc19.py", "beacon/drand19.py"]
def deny(m): print("DENIED:", m); raise SystemExit(3)
def grant(phase, root=S, now=None):
    from auth12 import ed25519_verify
    try: G = json.loads((root / "grant.json").read_text()); b = json.dumps(G["body"], sort_keys=True, separators=(",", ":")).encode(); g = G["body"]
    except Exception as e: deny(f"no readable grant ({type(e).__name__})")
    if (root / "REVOKED").exists(): deny("authorization revoked")
    pub = json.loads((S / "prereg.json").read_text())["grant_pubkey"]
    if not ed25519_verify(bytes.fromhex(pub), b, bytes.fromhex(G["sig"])): deny("bad signature")
    if (now or time.time()) > g["expires_unix"]: deny("grant expired")
    if phase not in g["phases"]: deny(f"phase {phase} not authorised")
    for p in BOUND:
        if g["sha256"].get(p) != sha(root / p): deny(f"{p} differs from the authorised version")
    return g
def train_salt(b, C, prereg_bytes):
    """training seeds come from a drand round fixed in the frozen protocol and published only after the freeze: nobody can pick a lucky salt or refreeze for one unnoticed"""
    from drand19 import check_hash
    if C["train_round"] <= 0 or b["round"] != C["train_round"] or not check_hash(b): deny("wrong or invalid training beacon")
    return "S20-TRAIN-" + hashlib.sha256(bytes.fromhex(b["randomness"]) + hashlib.sha256(prereg_bytes).digest()).hexdigest()
def train_beacon(out, C, issued):
    import drand19 as D; T = D.round_time(C["train_round"]); p = out / "train_beacon.json"
    if T < issued + C["beacon_min_lead_s"]: deny("training round too close to the grant")
    if time.time() < T: deny("training round not yet published")
    if p.exists(): return train_salt(json.loads(p.read_text()), C, (S / "prereg.json").read_bytes())          # fetched before by `fetch`, the run itself has no network
    b = D.fetch(C["train_round"]); old = json.loads(p.read_text()) if p.exists() else b
    if old["randomness"] != b["randomness"]: deny("stored training beacon differs")
    if not p.exists(): q = out / f".beacon{os.getpid()}"; q.write_text(json.dumps(b, indent=1)); os.replace(q, p)
    return train_salt(b, C, (S / "prereg.json").read_bytes())
def attempt(out, **k):          # append-only and hash-chained, written before any work: a hidden retry would break the count or the chain
    p = out / "attempts.jsonl"; import fcntl
    with open(p, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX); f.seek(0); L = f.read().splitlines(); prev = json.loads(L[-1])["hash"] if L else "GENESIS"; b = {"prev": prev, "unix": int(time.time()), "pid": os.getpid(), **k}; f.write(json.dumps({"hash": hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest(), "body": b}, sort_keys=True) + "\n"); f.flush(); os.fsync(f.fileno())
def usage(p, t0):          # descriptive; whole process so far, so replicates run in one process accumulate
    import resource; u = resource.getrusage(resource.RUSAGE_SELF); p.write_text(json.dumps({"wall_seconds": time.time() - t0, "cpu_seconds_process_total": u.ru_utime + u.ru_stime, "max_memory_mib": u.ru_maxrss / 1024, "threads": os.environ.get("STAGE19_THREADS", os.cpu_count()), "cpu_count": os.cpu_count()}, indent=1))
def main():
    phase, out = sys.argv[1], Path(sys.argv[2]); g = grant(phase); C = json.loads((S / "prereg.json").read_text()); out.mkdir(parents=True, exist_ok=True)
    import tempfile; os.environ["STAGE19_BUILD"] = tempfile.mkdtemp(prefix="stage20-build-")          # always compile the bound source; never load a library that happens to lie around
    import families19 as F, lib19 as X; from meta19 import LB, Ledger as Plain, train_replicate
    class Ledger(Plain):          # authorization is checked again before every batch of work, not only at the start
        def reserve(self, runs):
            why = "revoked" if (S / "REVOKED").exists() else "expired" if time.time() > g["expires_unix"] else None
            if why: self.write({"type": "stopped", "reason": f"authorization {why}"}); deny(f"authorization {why} during the run")
            super().reserve(runs)
    hdr = {"phase": phase, "grant_sha256": sha(S / "grant.json"), "prereg_sha256": sha(S / "prereg.json"), "started_unix": int(time.time())}
    if phase == "train":
        from control19 import nonmeta; salt = train_beacon(out, C, g["issued_unix"])
        if sys.argv[3:] == ["fetch"]: return
        hdr["train_salt"] = salt
        for r in map(int, sys.argv[3:]):
            if r not in range(C["replicates"]): deny("replicate outside preregistration")
            attempt(out, event="start", what=f"train_rep{r}"); led = Ledger(out / f"train_rep{r}.jsonl", g["max_runs_train_per_rep"], {**hdr, "rep": r}); t = time.time()          # mode x: an existing ledger is never overwritten
            assert LB == C["lineage_budget"]; train_replicate(r, C["T"], F.dev_families(), led, salt, mechanisms=r < C["mechanism_replicates"], report=lambda o: print(f"rep {r} {o['arm']} cycles {o['metagens']} adopted {o['adopted']} used {o['used']} {time.time()-t:.0f}s", flush=True))
            o = nonmeta(r, C["T"], F.dev_families(), led, salt); print(f"rep {r} NONMETA {X.show(o['solver'][0])} dev {o['dev_score']:.4f} {time.time()-t:.0f}s", flush=True); usage(out / f"resources_train_rep{r}.json", t); attempt(out, event="end", what=f"train_rep{r}", sha256=sha(out / f"train_rep{r}.jsonl"))
    elif phase == "final":
        import drand19 as D; from eval19 import arms_record, evaluate; rnd = int(sys.argv[3]); A = json.loads((S / "FINAL_ROUND.json").read_text())
        if rnd != A["round"]: deny("round differs from the committed announcement")
        if D.round_time(rnd) < A["announced_unix"] + C["beacon_min_lead_s"]: deny("round was too close to the announcement")
        if time.time() < D.round_time(rnd): deny("beacon round not yet published")
        if A.get("attempts_sha256") != sha(S / "results/train/attempts.jsonl"): deny("training attempt log differs from the announcement")
        for p, h in A["training_sha256"].items():
            if sha(S / p) != h: deny(f"training record {p} changed after the announcement")
        if not (out / "beacon.json").exists(): (out / "beacon.json").write_text(json.dumps(D.fetch(rnd), indent=1))
        b = json.loads((out / "beacon.json").read_text())
        if b["round"] != rnd or not D.check_hash(b): deny("wrong or invalid final beacon")
        if phase == "final" and len(sys.argv) > 4: return          # fetch only
        key = hashlib.sha256(bytes.fromhex(b["randomness"]) + bytes.fromhex(sha(S / "prereg.json"))).hexdigest()
        attempt(out, event="start", what="final_ledger"); meta = load_meta([S / p for p in A["training_sha256"]]); led = Ledger(out / "final_ledger.jsonl", g["max_runs_final"], {**hdr, "round": rnd, "key": key}); t = time.time()
        (out / "arms.json").write_text(json.dumps(arms_record(meta), indent=1))
        with open(out / "rows.jsonl", "x") as fo:
            for s in F.STRATA:
                for f in F.final_families(key, s, C["families_per_stratum"]):
                    fd = {k: getattr(f, k) for k in X.FAMF + X.FAMD + ["id", "name"]}; fo.write(json.dumps({"family": fd, "stratum": s}) + "\n")
                    for row in evaluate(meta, [f], C["lineages_per_cell"], led, key): fo.write(json.dumps(row) + "\n")
                    fo.flush(); print(f.name, f"{time.time()-t:.0f}s", flush=True)
        led.write({"type": "rows", "sha256": sha(out / "rows.jsonl"), "runs_reserved": led.runs}); usage(out / "resources_final.json", t); attempt(out, event="end", what="final_ledger", sha256=sha(out / "final_ledger.jsonl"))
    else: deny("unknown phase")
def load_meta(paths):
    m = {}
    for p in paths:
        prev = "GENESIS"
        for l in open(p):
            r = json.loads(l); b = r["body"]; assert b["prev"] == prev and hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest() == r["hash"], f"ledger chain broken: {p}"; prev = r["hash"]
            if b["type"] == "final": m[b["arm"], b["rep"]] = b
    return m
if __name__ == "__main__": main()
