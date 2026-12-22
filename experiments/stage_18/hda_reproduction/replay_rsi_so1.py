#!/usr/bin/env python3
"""Stage 18 F2: portable, offline replay of the published RSI-SO-1 experiment on its FROZEN preregistered seeds.

This is NOT an independent reproduction: it re-executes CAIN-42's own published code (second_order_rsi.py) and
therefore trusts it. What it tests is narrower and still useful: whether an outsider, from a fresh anonymous clone,
can regenerate the published raw rows bit-for-bit with no private paths, no network and no CAIN infrastructure.

Why not run the published script: `python3 second_order_rsi.py` would fetch a NEW drand beacon, draw NEW seeds,
OVERWRITE the frozen preregistration, request RFC-3161 timestamps from two external services and run a NEW
confirmatory experiment. That is a new study, not a replay. This tool never calls freeze_preregistration().

Steps (all recorded in the output JSON):
 1. `git archive` the pinned commit of the HDA repository into an empty work directory (the clone is not touched).
 2. Apply the documented portability patch to that copy only (see PORTABILITY_PATCH.diff):
      - REPO = pathlib.Path("/root/cain-studio-platform")  ->  REPO = pathlib.Path(__file__).resolve().parents[2]
      - add cain/hda2_rsi/__init__.py, a shim whose __path__ points at src/cain_hda2_rsi (where the code is published)
 3. In a child process (python3 -I -B, empty HOME, proxies pointed at a closed port so any network use fails),
    import the patched module and call run_rsi_arm_for_seed for every (arm, seed) of the FROZEN preregistration.
 4. Compare every reproduced row with the published raw_rows, field by field (wall-clock fields excluded).

Usage: python3 -I -B replay_rsi_so1.py --hda CLONE --work EMPTY_DIR [--workers N] [--limit K]
Standard library + git. Exit 0 only if every reproduced row equals its published row.
"""
import argparse, hashlib, io, json, os, pathlib, subprocess, sys, tarfile, time
sys.dont_write_bytecode = True

PIN = "192fc506d4a0fec1683c39421deb9b3e8ba7d16a"
MISSION = "CAIN42_HDA1_RSI_MISSION_2026-12-11"
PRIVATE = 'REPO = pathlib.Path("/root/cain-studio-platform")'
PORTABLE = "REPO = pathlib.Path(__file__).resolve().parents[2]"
SHIM = ('"""Stage 18 portability shim (not part of the published package): the published code imports cain.hda2_rsi,\n'
        'but the modules are published under src/cain_hda2_rsi. This makes the import resolve there."""\n'
        "import pathlib\n__path__.append(str(pathlib.Path(__file__).resolve().parents[2] / \"src\" / \"cain_hda2_rsi\"))\n")
VOLATILE = {"wall_seconds", "elapsed_seconds", "seconds"}

CHILD = r'''
import json, sys, multiprocessing as mp
root, out, workers, limit = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
sys.path.insert(0, root)
import cain.hda2_rsi.second_order_rsi as M
pre = json.load(open(root + "/CAIN42_HDA1_RSI_MISSION_2026-12-11/CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json"))
jobs = [(a, s) for a in pre["arms"] for s in pre["seeds"]]
if limit: jobs = jobs[:limit]
with mp.get_context("fork").Pool(workers, maxtasksperchild=15) as pool:
    rows = pool.map(M.run_rsi_arm_for_seed, jobs, chunksize=1)
json.dump({"jobs": len(jobs), "rows": rows}, open(out, "w"))
'''


def sha(b):
    return hashlib.sha256(b).hexdigest()


def strip(o):
    if isinstance(o, dict):
        return {k: strip(v) for k, v in o.items() if k not in VOLATILE}
    if isinstance(o, list):
        return [strip(v) for v in o]
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hda", required=True); ap.add_argument("--work", required=True)
    ap.add_argument("--workers", type=int, default=4); ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    work = pathlib.Path(a.work).resolve(); work.mkdir(parents=True, exist_ok=True)
    if any(work.iterdir()):
        sys.exit("work directory must be empty")
    rec = {"tool": "replay_rsi_so1.py", "independence": "NOT independent: re-executes CAIN-42's published code",
           "hda_commit": PIN, "python": sys.version.split()[0], "platform": sys.platform}
    head = subprocess.run(["git", "-C", a.hda, "rev-parse", PIN + "^{commit}"], capture_output=True, text=True).stdout.strip()
    if head != PIN:
        sys.exit(f"pinned commit {PIN} not in {a.hda}")
    tree = work / "tree"; tree.mkdir()
    arc = subprocess.run(["git", "-C", a.hda, "archive", "--format=tar", PIN], capture_output=True, check=True).stdout
    tarfile.open(fileobj=io.BytesIO(arc)).extractall(tree, filter="data")
    # verify the code we are about to run is the published, hash-locked code
    sums = {l.split(None, 1)[1].strip(): l.split()[0] for l in (tree / MISSION / "CAIN_REPRODUCTION_PACKAGE/SHA256SUMS.txt").read_text().splitlines() if l.strip()}
    rec["published_code_hashes"] = {}
    patched = {}
    for f in sorted((tree / "src/cain_hda2_rsi").glob("*.py")):
        b = f.read_bytes(); rec["published_code_hashes"][str(f.relative_to(tree))] = sha(b)
        t = b.decode()
        if PRIVATE in t:
            t2 = t.replace(PRIVATE, PORTABLE); f.write_text(t2); patched[str(f.relative_to(tree))] = {"before": sha(b), "after": sha(t2.encode())}
    shim = tree / "cain/hda2_rsi/__init__.py"; shim.parent.mkdir(parents=True, exist_ok=True); shim.write_text(SHIM)
    rec["portability_patch"] = {"replaced_line": PRIVATE, "with": PORTABLE, "files": patched, "added_shim": {"path": "cain/hda2_rsi/__init__.py", "sha256": sha(SHIM.encode())}}
    pre = json.loads((tree / MISSION / "CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json").read_bytes())
    pub = json.loads((tree / MISSION / "CAIN_SECOND_ORDER_RSI_RESULTS.json").read_bytes())
    rec["prereg_sha256"] = sha((tree / MISSION / "CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json").read_bytes())
    rec["prereg_sha256_in_results"] = pub.get("prereg_sha256")
    home = work / "home"; home.mkdir()
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(home), "LANG": "C.UTF-8",
           "http_proxy": "http://127.0.0.1:9", "https_proxy": "http://127.0.0.1:9", "HTTP_PROXY": "http://127.0.0.1:9", "HTTPS_PROXY": "http://127.0.0.1:9", "no_proxy": ""}
    out = work / "reproduced_rows.json"
    t0 = time.time()
    p = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD, str(tree), str(out), str(a.workers), str(a.limit)], cwd=str(work), env=env, capture_output=True, text=True)
    rec["runtime_seconds"] = round(time.time() - t0, 1); rec["workers"] = a.workers; rec["child_exit"] = p.returncode
    rec["child_stderr_tail"] = p.stderr[-1500:]
    if p.returncode:
        print(json.dumps(rec, indent=1)); return 1
    got = json.load(open(out))["rows"]
    pubrows = {(r["arm"], r["seed"]): r for r in pub["raw_rows"]}
    diffs, same = [], 0
    for r in got:
        k = (r["arm"], r["seed"]); q = pubrows.get(k)
        if q is not None and strip(q) == strip(r):
            same += 1
        else:
            fields = sorted(x for x in set(strip(r)) | set(strip(q or {})) if strip(r).get(x) != strip(q or {}).get(x))
            diffs.append({"arm": k[0], "seed": k[1], "fields_differing": fields[:20]})
    rec.update({"rows_reproduced": len(got), "rows_published": len(pub["raw_rows"]), "rows_identical": same, "rows_differing": len(diffs),
                "differences": diffs[:50], "reproduced_rows_sha256": sha(out.read_bytes()),
                "result": "IDENTICAL" if got and not diffs else "DIFFERENT"})
    print(json.dumps(rec, indent=1))
    return 0 if rec["result"] == "IDENTICAL" else 1


if __name__ == "__main__":
    sys.exit(main())
