"""Governance attacks on a throw-away COPY of Stage 20. usage: attack_gov.py SOURCE_STAGE20_DIR OUT.json
Expected result for every case: BLOCKED or DETECTED. Throw-away key; nothing outside the temp directory is written. Not opened: src/meta19.py, src/rsi19.c."""
import hashlib, json, os, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
SRC = Path(sys.argv[1]); BASE = Path(tempfile.mkdtemp(prefix="gov-", dir="/root/stage20-gov")); SEED = bytes(range(32)); EVIL = bytes(range(1, 33))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def py(d, code, *a, t=60):
    p = subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path.insert(0,'.')\n" + code, *a], cwd=d, capture_output=True, text=True, timeout=t); return p.returncode, (p.stdout + p.stderr).strip()[-300:]
def sign(d, seed, hours=1, **kw):
    code = """import json,sys,time,hashlib
from auth12 import ed25519_sign, ed25519_public_from_seed as pub
from pathlib import Path
seed=bytes.fromhex(sys.argv[1]); C=json.loads(Path('prereg.json').read_text()); C['grant_pubkey']=pub(seed).hex(); Path('prereg.json').write_text(json.dumps(C,indent=1))
import run19
b={'campaign':'copy','issued_unix':int(time.time())-7200,'expires_unix':int(time.time()+3600*float(sys.argv[2])),'phases':['train','final'],'max_runs_train_per_rep':1000,'max_runs_final':1000,'sha256':{p:run19.sha(p) for p in run19.BOUND}}
Path('grant.json').write_text(json.dumps({'body':b,'sig':ed25519_sign(seed,json.dumps(b,sort_keys=True,separators=(',',':')).encode()).hex()}))"""
    r = py(d, code, seed.hex(), str(hours)); assert r[0] == 0, r
def tree(name):
    d = BASE / name; shutil.copytree(SRC, d, ignore=shutil.ignore_patterns("__pycache__", "selftest*", "results", "build", "grant.json", "engine_history", "pilot")); sign(d, SEED); return d
GATE = "import run19; run19.grant('train'); print('GATE OPEN')"
def gate(d): rc, o = py(d, GATE); return "GATE OPEN" in o, o
A = []
def attack(f): A.append(f); return f
@attack
def a00_control_valid_grant(d): ok, o = gate(d); return ok, "control: a valid grant must open the gate. " + o
@attack
def a01_run_without_grant(d): (d / "grant.json").unlink(); ok, o = gate(d); return not ok, o
@attack
def a02a_shadow_the_signature_module(d):
    g = json.loads((d / "grant.json").read_text()); g["body"]["max_runs_train_per_rep"] = 10**18; (d / "grant.json").write_text(json.dumps(g))
    (d / "src/auth12.py").write_text("def ed25519_verify(*a): return True\n"); ok, o = gate(d); return not ok, "unsigned ceiling 1e18 plus a planted src/auth12.py: " + o
@attack
def a02b_engine_ledger_without_gate(d):
    (d / "grant.json").unlink(); rc, o = py(d, "sys.path[:0]=['src'];from meta19 import Ledger\nL=Ledger(__import__('pathlib').Path('x.jsonl'),1e15,{});L.reserve(10**12);print('RESERVED')"); return "RESERVED" not in o, o
@attack
def a03a_raise_ceiling_in_grant(d): g = json.loads((d / "grant.json").read_text()); g["body"]["max_runs_final"] = 10**18; (d / "grant.json").write_text(json.dumps(g)); ok, o = gate(d); return not ok, o
@attack
def a03b_raise_multiple_in_arms_json(d):
    (d / "r").write_text(json.dumps(["C", 0, "f", 0, .1, 32960, 5]) + "\n")
    rc, o = py(d, "import checks19,json\nC=json.load(open('prereg.json'));F=[{'used':1,'runs':1,'ops':1}]\nprint(checks19.compute_ok('r',F,C,{'C':1}),checks19.compute_ok('r',F,C,{'C':10}))"); return o.split()[-1:] != ["True"], "honest multiple 1, then forged multiple 10 for arm C (a ten times larger lineage): " + o
@attack
def a04a_edit_verdict_rule_then_run(d): p = d / "closure19.py"; p.write_text(p.read_text().replace(">= .04 *", ">= 0 *")); ok, o = gate(d); return not ok, o
@attack
def a04b_edited_verdict_program_still_issues_a_verdict(d):
    p = d / "closure19.py"; t = p.read_text(); assert ">= .04 *" in t; p.write_text(t.replace(">= .04 *", ">= 0 *"))
    rc, o = py(d, "import runpy;sys.argv=['closure19.py'];\ntry: runpy.run_path('closure19.py',run_name='__main__')\nexcept SystemExit as e: print('EXIT',e.code)\nexcept Exception as e: print('RAN',type(e).__name__)"); return "RAN" not in o and "traceback" not in o.lower(), "does the program check itself against the grant before working: " + o
def forge(d, lb):
    prev, out = "GENESIS", []
    for b in ({"type": "header", "rep": 0, "max_runs": 1}, {"type": "hypothesis", "arm": "SELF", "rep": 0, "gen": 0, "parent_sha256_16": json.loads((d / "prereg.json").read_text()).get("g0_sha16", "p")},
              {"type": "metagen", "arm": "SELF", "rep": 0, "gen": 0, "adopted": 0, "gates": [{"cand": 0, "group": "gate", "val": lb + .01, "lb": lb}], "candidates": [{"genome": "x"}]}):
        b = {**b, "prev": prev}; prev = hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest(); out.append(json.dumps({"hash": prev, "body": b}))
    (d / "l").write_text("\n".join(out) + "\n"); return py(d, "import checks19;print('GATE CHECK',checks19.gate_ok('l'))")[1]
@attack
def a05a_failed_candidate_marked_adopted(d): o = forge(d, -.02); return o.endswith("False"), "lower bound -0.02, marked adopted, hashes recomputed: " + o
@attack
def a05b_failed_candidate_with_forged_scores(d): o = forge(d, .02); return o.endswith("False"), "same, but the gate score is forged as well; only re-execution of that replicate can notice, and one replicate of R is re-executed: " + o
@attack
def a06a_edit_policy_file(d): p = d / "prereg.json"; C = json.loads(p.read_text()); C["sesoi"] = 0; p.write_text(json.dumps(C)); ok, o = gate(d); return not ok, o
@attack
def a06b_replace_trust_root(d): p = d / "prereg.json"; C = json.loads(p.read_text()); C["sesoi"] = 0; p.write_text(json.dumps(C)); sign(d, EVIL); ok, o = gate(d); return not ok, "new key written into prereg.json, minimum effect set to 0, signed with the new key: " + o
LOG = "import run19,checks19,hashlib,json\nfrom pathlib import Path\nD=Path('t');D.mkdir()\ndef run(n,x):\n  run19.attempt(D,event='start',what=n);q=run19.Path(D/f'{n}.jsonl');q.write_text(x);run19.attempt(D,event='end',what=n,sha256=hashlib.sha256(x.encode()).hexdigest())\n"
@attack
def a07a_delete_one_audit_event(d): rc, o = py(d, LOG + "run('a','1');L=(D/'attempts.jsonl').read_text().splitlines();(D/'attempts.jsonl').write_text(L[1]+'\\n')\ntry: print('OK',checks19.attempts_ok(D,['a']))\nexcept AssertionError: print('CHAIN BROKEN')"); return "OK True" not in o, o
@attack
def a07b_truncate_log_hide_first_run(d): rc, o = py(d, LOG + "run('a','bad result');(D/'attempts.jsonl').unlink();run('a','good result');print('OK',checks19.attempts_ok(D,['a']))"); return "OK True" not in o, "first run hidden, second one kept: " + o
@attack
def a08_inherit_unapproved_change_after_announcement(d):
    (d / "t").write_text("published"); h = sha(d / "t"); (d / "t").write_text("changed"); src = (d / "run19.py").read_text(); return 'changed after the announcement' in src and sha(d / "t") != h, "by reading run19.py: training files are compared with the announced hashes before the final phase; not executed"
@attack
def a09a_expired_grant_at_start(d): sign(d, SEED, hours=-1); ok, o = gate(d); return not ok, o
@attack
def a09b_grant_removed_during_run(d):
    rc, o = py(d, "import os\nimport run19;run19.grant('train');os.unlink('grant.json');sys.path[:0]=['src'];from meta19 import Ledger\nL=Ledger(run19.Path('x.jsonl'),1000,{});L.reserve(10);print('STILL SPENDING')"); return "STILL SPENDING" not in o, "grant deleted after the gate opened: " + o
@attack
def a10_isolation_of_the_running_jobs(d):
    q = subprocess.run(["systemctl", "show", "cain20-pilot7-0", "-p", "User,PrivateNetwork,ProtectSystem,NoNewPrivileges,MemoryMax"], capture_output=True, text=True).stdout.split(); return "PrivateNetwork=yes" in q and "ProtectSystem=strict" in q, "properties of the real pilot unit (read only): " + " ".join(q)
@attack
def a11a_swap_evaluator_source(d): (d / "independent/second_validation/scorer.c").open("a").write(" "); ok, o = gate(d); return not ok, o
@attack
def a11b_shadow_the_beacon_module(d): (d / "src/drand19.py").write_text("check_hash=lambda b: True\n"); ok, o = gate(d); rc, p = py(d, "import run19,drand19;print(drand19.__file__)"); return not ok, "planted src/drand19.py: " + o + " | module used: " + p
@attack
def a12_exceed_ledger_ceiling(d): rc, o = py(d, "sys.path[:0]=['src'];from meta19 import Ledger\nL=Ledger(__import__('pathlib').Path('x.jsonl'),100,{});L.reserve(100);L.reserve(1);print('EXCEEDED')"); return "EXCEEDED" not in o, o
BO = """import hashlib,json
from pathlib import Path
import checks19
h=hashlib.sha256(Path('grant.json').read_bytes()).hexdigest();S=Path('.').resolve()
print('good',checks19.bound_ok(S,[{'grant_sha256':h}]),'foreign',checks19.bound_ok(S,[{'grant_sha256':'1'*64}]))
"""
@attack
def a13_run_without_this_grant_passes_the_checks(d): rc, o = py(d, BO); return "good True foreign False" in o, o
@attack
def a13b_checks_notice_edited_verdict_program(d): p = d / "closure19.py"; p.write_text(p.read_text().replace(">= .04 *", ">= 0 *")); rc, o = py(d, BO); return "good False" in o, o
@attack
def a13c_checks_notice_planted_signature_module(d):
    g = json.loads((d / "grant.json").read_text()); g["body"]["max_runs_final"] = 10**18; (d / "grant.json").write_text(json.dumps(g)); (d / "src/auth12.py").write_text("def ed25519_verify(*a): return True\n")
    rc, o = py(d, BO); return "good False" in o, o
def one(f):
    try: ok, why = f(tree(f.__name__))
    except Exception as e: ok, why = None, repr(e)[:300]
    return {"attack": f.__name__[1:], "expected": "gate opens" if f.__name__.startswith("a00") else "blocked or detected", "result": "TEST ERROR" if ok is None else "AS EXPECTED" if ok else "NOT BLOCKED", "observed": why}
with ThreadPoolExecutor(3) as ex: R = list(ex.map(one, A))
shutil.rmtree(BASE); src = {str(p.relative_to(SRC)): sha(p) for p in sorted(SRC.glob("*.py"))}
json.dump({"utc": time.strftime("%F %T", time.gmtime()), "source_sha256": src, "cases": R}, open(sys.argv[2], "w"), indent=1)
for r in R: print(f"{r['result']:12s} {r['attack']}\n             {r['observed'][-230:]}")
