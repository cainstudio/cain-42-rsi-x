"""Re-execution from recorded seeds, no grant needed because nothing new is measured. usage: reproduce19.py train REP PUBLISHED_LEDGER | final FAMILY..."""
import gzip, hashlib, json, sys, tempfile, time; from pathlib import Path
S = Path(__file__).resolve().parent; sys.path[:0] = [str(S), str(S / "src"), str(S / "beacon")]
C = json.loads((S / "prereg.json").read_text()); t = time.time()
if sys.argv[1] == "train":
    from meta19 import Ledger, train_replicate; from control19 import nonmeta; from families19 import dev_families
    from run19 import train_salt; salt = train_salt(json.loads((S / "results/train/train_beacon.json").read_text()), C, (S / "prereg.json").read_bytes()); r = int(sys.argv[2]); p = Path(tempfile.mkdtemp()) / "l"; led = Ledger(p, 1e15, {})
    train_replicate(r, C["T"], dev_families(), led, salt, mechanisms=r < C["mechanism_replicates"])
    nonmeta(r, C["T"], dev_families(), led, salt); B = lambda q: [{k: v for k, v in json.loads(l)["body"].items() if k != "prev"} for l in open(q)][1:]
    a, b = B(p), B(sys.argv[3]); ok = json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True); print(f"replicate {r}: {len(a)} records, identical to published: {ok} ({time.time()-t:.0f}s)"); sys.exit(not ok)
import run19; from eval19 import evaluate; from families19 import STRATA, final_families; from meta19 import Ledger
D = S / "results/final"; key = json.loads(open(D / "final_ledger.jsonl").readline())["body"]["key"]; A = json.loads((S / "FINAL_ROUND.json").read_text()); meta = run19.load_meta([S / p for p in A["training_sha256"]]); pub = {}; bad = n = 0
for l in gzip.open(D / "rows.jsonl.gz", "rt"):
    r = json.loads(l)
    if isinstance(r, list) and r[2] in sys.argv[2:]: pub[r[0], r[1], r[2], r[3]] = r
for s in STRATA:
    for f in final_families(key, s, C["families_per_stratum"]):
        if f.name in sys.argv[2:]:
            for r in evaluate(meta, [f], C["lineages_per_cell"], Ledger(Path(tempfile.mkdtemp()) / "l", 1e15, {}), key): n += 1; bad += json.loads(json.dumps(r)) != pub.pop((r[0], r[1], r[2], r[3]), None)
print(f"{n} rows re-executed, {bad} differ, {len(pub)} published rows not reproduced ({time.time()-t:.0f}s)"); sys.exit(bool(bad or pub or not n))
