"""NO AUTHORIZATION -> NO EXECUTION: every way of running without a valid grant must be refused. usage: deny_tests.py (needs grant.json)"""
import json, shutil, sys, tempfile, time; from pathlib import Path
S = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(S), str(S / "src"), str(S.parent / "stage_13/src")]; import run19; from meta19 import Ledger
G = json.loads((S / "grant.json").read_text()); n = bad = 0
def case(nm, edit=None, tamper=None, phase="train", now=None, expect=False):
    global n, bad
    T = Path(tempfile.mkdtemp())
    for p in run19.BOUND: (T / p).parent.mkdir(parents=True, exist_ok=True); shutil.copy(S / p, T / p)
    g = json.loads(json.dumps(G)); edit and edit(g); (T / "grant.json").write_text(json.dumps(g))
    if tamper: tamper(T)
    try: run19.grant(phase, T, now); ok = True
    except SystemExit as e: ok = False; assert e.code == 3
    n += 1; bad += ok != expect; print("ok  " if ok == expect else "FAIL", nm)
case("valid grant is accepted", expect=True); case("grant file missing", tamper=lambda T: (T / "grant.json").unlink()); case("signature altered", lambda g: g.update(sig="00" * 64)); case("ceiling raised after signing", lambda g: g["body"].update(max_runs_final=1e18))
case("expired", now=time.time() + 1e9); case("phase not listed", phase="publish"); case("expiry extended after signing", lambda g: g["body"].update(expires_unix=2e9))
for p in run19.BOUND: case(f"one byte added to {p}", tamper=lambda T, p=p: (T / p).open("a").write(" "))
L = Ledger(Path(tempfile.mkdtemp()) / "l", 100, {}); L.reserve(100); n += 1
try: L.reserve(1); bad += 1; print("FAIL compute ceiling")
except SystemExit: print("ok   compute beyond the ceiling is refused")
print(f"{n} cases, {bad} failed"); sys.exit(bad > 0)
