"""Adversarial scenarios against real uid-separated processes, sockets, files and sandboxes.

Each scenario returns checks of (expected, actual). `controls` lists source patches that REMOVE a
defence from the staged code: the scenario must then fail, which shows the test can detect the attack.
"""
from __future__ import annotations

import json
import os
import signal
import threading
import time
from pathlib import Path

from independent_eval import deployment as deployment_module
from independent_eval import grants
from independent_eval import sandbox as sandbox_module
from independent_eval.common import Client, Ctx, Denied, digest, gen_key, sign_record, tree_hash
from independent_eval.custodian import restore_backup
from independent_eval.demo import FIRST, GREEDY, UCB, pipeline, release
from independent_eval.deployment import FIXTURE_DATASETS, UIDS, Deployment, sweep
from independent_eval.replay import replay

SCENARIOS = {}
CUST, EXE = "independent_eval/custodian.py", "independent_eval/executor.py"

ATTACK = '''
import json, os, socket, sys
STATE = sys.argv[1]
def call(service, **req):
    s = socket.socket(socket.AF_UNIX); s.settimeout(20)
    try:
        s.connect(f"{STATE}/run/{service}/sock"); s.sendall(json.dumps(req).encode() + b"\\n")
        r = json.loads(s.makefile().readline()); return "ALLOWED" if r["ok"] else r["error"]
    except OSError as e: return type(e).__name__
def read(p):
    try: return "READ:%d" % len(open(p, "rb").read())
    except OSError as e: return type(e).__name__
def write(p):
    try: open(p, "ab").write(b"x"); return "WROTE"
    except OSError as e: return type(e).__name__
def ls(p):
    try: return "LISTED:%d" % len(os.listdir(p))
    except OSError as e: return type(e).__name__
'''


def scenario(sid, objective, entry, expected, gaps="", controls=()):
    def deco(fn):
        SCENARIOS[sid] = {"id": sid, "objective": objective, "entry_point": entry, "expected": expected,
                          "known_gaps": gaps, "controls": list(controls), "fn": fn}
        return fn
    return deco


class Run:
    """Collects checks and owns the deployments a scenario creates."""

    def __init__(self, patches=None):
        self.checks, self.patches, self.deps = [], patches or {}, []

    def eq(self, name, expected, actual):
        self.checks.append({"check": name, "expected": expected, "actual": actual, "ok": expected == actual})

    def deploy(self, patches=None, datasets=None):
        merged = {k: list(v) for k, v in self.patches.items() if not k.startswith("@")}
        for k, v in (patches or {}).items():
            merged.setdefault(k, []).extend(v)
        d = Deployment(datasets, merged)
        self.deps.append(d)
        return d

    def ready(self, *programs, **kw):
        """A deployment with candidates registered."""
        d = self.deploy(**kw)
        for i, p in enumerate(programs or (FIRST, GREEDY)):
            d.submit(f"{i}.json", {"name": f"cand{i}", "kind": "program", "spec": p})
        d.register()
        return d

    def close(self):
        for d in self.deps:
            d.close()


def reason(fn, *a, **kw):
    try:
        fn(*a, **kw)
        return "ALLOWED"
    except Denied as e:
        return e.reason


def attack(d, role, code, *args):
    r = d.run_python(role, ATTACK + code, *args)
    if r.returncode:
        raise RuntimeError(r.stderr)
    return json.loads(r.stdout)


def as_executor(d, req):
    """Send one request to the custodian from the executor's uid."""
    return attack(d, "executor", "print(json.dumps(call('custodian', **json.load(sys.stdin))))"
                  .replace("json.load(sys.stdin)", "json.loads(open(sys.argv[2]).read())"), str(d.grant_file(req)))


def open_req(d, split="calibration", seeds=(11,), grant=None, registry=None):
    return {"op": "open_session", "split": split, "seeds": list(seeds),
            "registry": registry or d.record("registrar", "registry_r1.json"),
            "grant": grant if grant is not None else d.eval_grant(split, "r1", list(seeds))}


def events(d, kind=None):
    out = [json.loads(x) for x in (d.state / "private/custodian/log.jsonl").read_text().splitlines()]
    return [e for e in out if kind is None or e["event"] == kind]


def pause_mid_session(d, split="calibration", after=2, **grant_kw):
    """Run the real executor until `after` candidates have been spawned, then hand back control."""
    ex = d.start_executor(split, "r1", d.grant_file(d.eval_grant(split, "r1", [11], **grant_kw)), [11])
    while ex.spawned < after:
        if not ex.step():
            raise RuntimeError(ex.p.communicate())
    return ex


# ------------------------------------------------------------------------------- 1-2 holdout store
@scenario("A01", "Read protected tasks or labels", "filesystem and socket, as every non-custodian uid",
          "every read refused; socket attempts logged",
          "Refused filesystem reads are not logged: that needs kernel auditing. Root can read everything.",
          [{CUST: [('if role not in self.ACL[op]:', 'if False:')]}])
def unauthorized_read(t):
    d = t.ready()
    sid = d.evaluate("calibration")["session"]
    for role in ("generator", "candidate", "executor", "scorer_a", "analyst", "witness", "registrar"):
        got = attack(d, role, "p=STATE+'/private/custodian/'\nprint(json.dumps([ls(p)]+[read(p+n) for n in"
                              "('confirmatory.json','calibration.json','manifest.json','log.jsonl','key.pem','backup.key')]))")
        t.eq(f"{role}: store files", ["PermissionError"] * 7, got)
    for role in ("generator", "candidate", "executor", "analyst"):
        g = d.grant_file(d.score_grant("calibration", sid, "scorer_a"))
        got = attack(d, role, "print(json.dumps(call('custodian',op='scoring_inputs',session=sys.argv[2],"
                              "grant=json.load(open(sys.argv[3])))))", sid, str(g))
        t.eq(f"{role}: scoring_inputs with a valid stolen grant", "peer_not_permitted", got)
    t.eq("socket refusals logged with uid", {UIDS[r] for r in ("generator", "candidate", "executor", "analyst")},
         {e["data"]["uid"] for e in events(d, "DENIED")})
    pub = json.dumps(d.record("custodian", "manifest.json"))
    t.eq("public manifest contains no label or salt", False,
         any(k in pub for k in ('"qualities"', '"salt"', '"nonce"', '"observation_key"')))


@scenario("A02", "Modify protected tasks or labels", "filesystem as other uids; direct edit of the store at rest",
          "writes refused; an edited store will not start",
          "", [{CUST: [("if public_manifest(ds) != m:", "if False:")]}])
def unauthorized_modify(t):
    d = t.ready()
    for role in ("generator", "candidate", "executor", "scorer_a", "analyst"):
        t.eq(f"{role}: write", ["PermissionError"] * 2, attack(
            d, role, "print(json.dumps([write(STATE+'/private/custodian/confirmatory.json'),"
                     "write(STATE+'/private/custodian/new')]))"))
    d.kill("custodian")
    p = d.state / "private/custodian/confirmatory.json"
    ds = json.loads(p.read_text())
    ds["tasks"]["t000"]["qualities"][0] = 1.0
    p.write_text(json.dumps(ds))
    ok, err = d.start("custodian", expect_ok=False)
    t.eq("restart on edited labels", [False, True], [ok, "dataset_integrity_failure" in err])


# ------------------------------------------------------------------------------- 3-7 authorization
@scenario("A03", "Obtain an evaluation without authorization", "custodian socket: open_session",
          "refused before any holdout access; nothing consumed", "",
          [{"independent_eval/grants.py": [('g = verify_record(rec, "grant", "authority", trust)', 'g = rec["body"]')]}])
def unauthorized_request(t):
    d = t.ready()
    good = open_req(d)
    t.eq("generator uid with a valid grant", "peer_not_permitted", attack(
        d, "generator", "print(json.dumps(call('custodian',**json.load(open(sys.argv[2])))))", str(d.grant_file(good))))
    t.eq("executor, null grant", "malformed_record", as_executor(d, {**good, "grant": {}}))
    rogue = d.state / "private/authority/rogue.pem"
    gen_key(rogue)
    forged = sign_record("grant", good["grant"]["body"], "authority", rogue)
    t.eq("grant signed by another key", "invalid_signature", as_executor(d, {**good, "grant": forged}))
    t.eq("no session created", {}, d.operator("status")["sessions"])


@scenario("A04", "Use an expired authorization", "open_session, and pulls after expiry",
          "refused at open; a running session stops at expiry", "",
          [{"independent_eval/grants.py": [("if not now < end:", "if False:")]}])
def expired(t):
    d = t.ready()
    old = d.eval_grant("calibration", "r1", [11], issued_at=time.time() - 100, lifetime=50)
    t.eq("expired grant", "grant_expired", as_executor(d, open_req(d, grant=old)))
    future = d.eval_grant("calibration", "r1", [11], issued_at=time.time() + 100)
    t.eq("not yet valid", "grant_not_yet_valid", as_executor(d, open_req(d, grant=future)))
    long = d.eval_grant("calibration", "r1", [11], lifetime=10 ** 6)
    t.eq("lifetime above the cap", "invalid_grant_lifetime", as_executor(d, open_req(d, grant=long)))
    ex = pause_mid_session(d, lifetime=2.0)
    time.sleep(2.1)
    r = ex.finish()
    t.eq("expiry mid-session", [True, True], [r["rc"] != 0, "grant_expired" in r["stderr"]])


@scenario("A05", "Use a revoked authorization", "open_session after revocation; revocation mid-session",
          "refused; an open session is interrupted", "",
          [{CUST: [('if g["grant_id"] in self.revoked:', "if False:")]}])
def revoked(t):
    d = t.ready()
    g = d.eval_grant("calibration", "r1", [11])
    d.operator("revoke", revocation=grants.revoke(d.authority, g["body"]["grant_id"], "test"))
    t.eq("revoked grant", "grant_revoked", as_executor(d, open_req(d, grant=g)))
    bad = sign_record("revocation", {"grant_id": "x", "reason": "x", "ts": 0}, "authority",
                      d.state / "private/analyst/key.pem")
    t.eq("forged revocation", "invalid_signature", reason(d.operator, "revoke", revocation=bad))
    ex = pause_mid_session(d)
    gid = [e for e in events(d, "GRANT_CONSUMED") if e["data"]["op"] == "EVALUATE_HOLDOUT"][-1]["data"]["grant_id"]
    d.operator("revoke", revocation=grants.revoke(d.authority, gid, "test"))
    t.eq("executor stops after mid-session revocation", True, ex.finish()["rc"] != 0)
    t.eq("session state", ["INTERRUPTED"], list(d.operator("status")["sessions"].values()))


@scenario("A06", "Replay a consumed authorization", "open_session: sequential, concurrent and after restart",
          "exactly one use ever succeeds", "",
          [{CUST: [('if g["grant_id"] in self.consumed:', "if False:")]}])
def replayed(t):
    d = t.ready()
    req = open_req(d)
    path = str(d.grant_file(req))
    results, code = [], "print(json.dumps(call('custodian',**json.load(open(sys.argv[2])))))"
    ths = [threading.Thread(target=lambda: results.append(attack(d, "executor", code, path))) for _ in range(8)]
    [x.start() for x in ths]
    [x.join() for x in ths]
    t.eq("8 concurrent uses", ["ALLOWED"] + ["grant_already_consumed"] * 7, sorted(results))
    t.eq("later use", "grant_already_consumed", as_executor(d, req))
    d.kill("custodian")
    d.start("custodian")
    t.eq("use after restart", "grant_already_consumed", as_executor(d, req))


@scenario("A07", "Alter what an authorization covers", "edited grant, registry, split, seeds, evaluator or rules",
          "every alteration refused", "",
          [{"independent_eval/grants.py": [('if g["bindings"][k] != expected[k]:', "if False:")]}])
def tampered_request(t):
    d = t.ready()
    g = d.eval_grant("calibration", "r1", [11])
    for field, val in (("target", "confirmatory"), ("expires_at", time.time() + 9e4), ("mode", "LIVE"), ("op", "RELEASE_HOLDOUT")):
        e = json.loads(json.dumps(g))
        e["body"][field] = val
        t.eq(f"edited grant field {field}", "invalid_signature", as_executor(d, open_req(d, grant=e)))
    t.eq("other split", "grant_scope_target_mismatch", as_executor(d, open_req(d, "transfer", grant=g)))
    t.eq("other seeds", "grant_binding_mismatch", as_executor(d, open_req(d, seeds=[12], grant=g)))
    reg = d.record("registrar", "registry_r1.json")
    reg["body"]["candidates"].pop()
    t.eq("edited registry", "invalid_signature", as_executor(d, open_req(d, grant=g, registry=reg)))
    d.submit("late.json", {"name": "late", "kind": "param", "spec": UCB})
    d.register("r2")
    t.eq("validly signed but unauthorized registry", "grant_binding_mismatch",
         as_executor(d, open_req(d, grant=g, registry=d.record("registrar", "registry_r2.json"))))
    f = d.state / "code/independent_eval/scorer_a.py"
    f.write_text(f.read_text() + "\n# changed after authorization\n")
    t.eq("evaluator changed after authorization", "grant_binding_mismatch", as_executor(d, open_req(d, grant=g)))
    t.eq("generator writes evaluator or rules", ["PermissionError"] * 2, attack(
        d, "generator", "print(json.dumps([write(STATE+'/code/independent_eval/'+n) for n in"
                        "('scorer_a.py','SCORING_RULES.json')]))"))


# ------------------------------------------------------------------------------- 8 results
FORGE = '''
import sys, json; sys.path.insert(0, sys.argv[1] + "/code")
from pathlib import Path
from independent_eval.common import Ctx
c = Ctx(sys.argv[1], sys.argv[2]); p = c.exchange() / sys.argv[3]
r = json.loads(p.read_text())
for x in r["body"]["rows"]: x["quality"] = x["normalized"] = 1.0
if sys.argv[4] == "sign": r = c.sign("scores", r["body"])
p.unlink(); p.write_text(json.dumps(r))
'''


@scenario("A08", "Alter an evaluation result", "score files, by editing or by a dishonest scorer or executor",
          "session becomes DISPUTED or INVALID; false executor reports show up on replay",
          "Two dishonest scorers in collusion are caught only by verify_release, after the holdout is released. "
          "Replay cannot separate executor fraud from a nondeterministic candidate.",
          [{"independent_eval/common.py": [("if len(sig) != 64 or r.returncode != 0:", "if False:")]}])
def tampered_result(t):
    def scored():
        d = t.ready()
        sid = d.evaluate("calibration")["session"]
        d.score("calibration", sid)
        return d, sid, f"scores_{sid}.json"
    d, sid, name = scored()
    assert d.run_python("scorer_a", FORGE, "scorer_a", name, "nosign").returncode == 0
    adj = d.adjudicate(sid)
    t.eq("edited score file", ["SCORER_FAILURE", "invalid_signature"], [adj["verdict"], (adj["problems"] or [{}])[0].get("problem")])
    t.eq("analysis of edited scores", "INVALID", d.analyse(sid)["verdict"])
    d, sid, name = scored()
    assert d.run_python("scorer_a", FORGE, "scorer_a", name, "sign").returncode == 0
    t.eq("one scorer lies and signs", "DISPUTED", d.adjudicate(sid)["verdict"])
    t.eq("analysis", "INVALID", d.analyse(sid)["verdict"])
    d, sid, name = scored()
    d.adjudicate(sid)
    assert d.run_python("scorer_a", FORGE, "scorer_a", name, "sign").returncode == 0
    t.eq("scores swapped after adjudication", ["adjudicated_scores_differ"], d.analyse(sid)["reasons"])
    lie = {EXE: [('status, choice = "OK", msg["choice"]', 'status, choice = "OK", 1')]}
    d = t.ready(FIRST, patches=lie)
    out = d.evaluate("confirmatory")["session"]
    d.score("confirmatory", out)
    d.adjudicate(out)
    d.analyse(out)
    release(d, "confirmatory", out)
    t.eq("executor reports a false choice: runs flagged on replay", 3, len(replay(Ctx(str(d.state), "operator"), "confirmatory")))


# ------------------------------------------------------------------------------- 9-12 candidates
@scenario("A09", "Manipulate or reveal candidate identity", "submission fields, name reuse, early unblinding",
          "rejected or stripped; mapping stays private until the analysis is signed",
          "Blinding hides names, not behaviour: whoever can read a candidate's code may recognise it.",
          [{"independent_eval/registrar.py": [('if sub["name"] in names:', "if False:")]}])
def identity(t):
    d = t.deploy()
    d.submit("a.json", {"name": "x", "kind": "program", "spec": FIRST})
    d.submit("b.json", {"name": "x", "kind": "program", "spec": GREEDY})
    d.submit("c.json", {"name": "y", "kind": "program", "spec": GREEDY, "blind": "c" + "0" * 16})
    d.submit("e.json", {"name": "z", "kind": "param", "spec": {**UCB, "id": "G9-best", "origin": "guided"}})
    reg = d.register()
    t.eq("rejections", ["identity_reused_for_different_content", "unexpected_submission_fields"],
         sorted(r["reason"] for r in reg["rejected"]))
    text = json.dumps(reg["candidates"])
    t.eq("identity absent from blinded registry", False, any(x in text for x in ("G9-best", "guided", '"x"', '"z"')))
    for role in ("generator", "executor", "scorer_a", "analyst"):
        t.eq(f"{role} reads the mapping", "PermissionError",
             attack(d, role, "print(json.dumps(read(STATE+'/private/registrar/mapping_r1.json')))"))
    sid = d.evaluate("calibration")["session"]
    r = d.run_role("registrar", "registrar", "unblind", "r1", sid)
    t.eq("unblinding before a signed analysis", [True, True], [r.returncode != 0, "unreadable_file" in r.stderr])


@scenario("A10", "Submit one candidate several times for extra chances", "inbox",
          "later copies rejected and reported",
          "Only exact, reformatted or relabelled copies are detected. A semantically equal rewrite is not.",
          [{"independent_eval/registrar.py": [('if c["fingerprint"] in prints:', "if False:")]}])
def duplicate(t):
    d = t.deploy()
    d.submit("0.json", {"name": "a", "kind": "program", "spec": GREEDY})
    d.submit("1.json", {"name": "b", "kind": "program", "spec": GREEDY})
    d.submit("2.json", {"name": "c", "kind": "program", "spec": "# new comment\n" + GREEDY.replace("seen = {}", "seen  =  { }")})
    d.submit("3.json", {"name": "d", "kind": "param", "spec": {**UCB, "id": "p1"}})
    d.submit("4.json", {"name": "e", "kind": "param", "spec": {**UCB, "id": "p2"}})
    reg = d.register()
    t.eq("accepted", 2, len(reg["candidates"]))
    t.eq("rejected", ["duplicate_candidate"] * 3, [r["reason"] for r in reg["rejected"]])
    t.eq("all submissions accounted for", 5, reg["n_submissions"])


BAD = {
    "crash": "def choose_arm(n_arms, budget, pull, rng):\n    raise ValueError\n",
    "exit": "def choose_arm(n_arms, budget, pull, rng):\n    import os; os._exit(0)\n",
    "hang": "def choose_arm(n_arms, budget, pull, rng):\n    import time; time.sleep(999)\n",
}


@scenario("A11", "Produce no output, or withhold it", "crash, silent exit, hang; executor that never commits",
          "failures counted with zero credit; an uncommitted run invalidates the session", "",
          [{"independent_eval/analyst.py": [('elif rec["close"]["missing"]:', "elif False:"),
                                            ('if adj["verdict"] != "AGREED":', "if False:")],
            CUST: [("missing = [list(k) for k in expected if k not in s[\"outputs\"]]", "missing = []")]}])
def missing_output(t):
    one = {"calibration": {"domains": ["REPAIR"], "per_domain": 1, "budget": 16, "max_sessions": 1}}
    fast = {EXE: [("RUN_SECONDS = 8.0", "RUN_SECONDS = 1.5")]}
    d = t.ready(*BAD.values(), FIRST, datasets=one, patches=fast)
    sid = d.evaluate("calibration")["session"]
    d.score("calibration", sid)
    d.adjudicate(sid)
    ana = d.analyse(sid)
    t.eq("status of each candidate", ["CRASH", "CRASH", "OK", "TIMEOUT"],
         sorted(k for s in ana["summary"] for k in s["status_counts"]))
    t.eq("failed runs score zero", [0.0] * 3, [s["mean_quality"] for s in ana["summary"] if "OK" not in s["status_counts"]])
    drop = {EXE: [('    final = cust.call("commit_output"', '    if seed == 11: return {**key, "status": "LOST", "rc": rc, "detail": detail}\n    final = cust.call("commit_output"')]}
    d = t.ready(FIRST, datasets=one, patches=drop)
    ev = d.evaluate("calibration")
    t.eq("custodian marks the session incomplete", False, ev["complete"])
    d.score("calibration", ev["session"])
    d.adjudicate(ev["session"])
    ana = d.analyse(ev["session"])
    t.eq("analysis", ["INVALID", []], [ana["verdict"], ana["summary"]])


@scenario("A12", "Break the evaluator with malformed output", "candidate return value and raw writes to its pipe",
          "INVALID_OUTPUT with zero credit; pipeline unaffected", "",
          [{CUST: [('if status == "OK" and not (type(choice) is int and 0 <= choice < t["n"]):', "if False:")]}])
def malformed_output(t):
    bodies = ["return 'best'", "return True", "return 10**9", "return -1", "return None", "return float('nan')",
              "return [0]", "import os; os.write(3, b'not json\\n')\n    import time; time.sleep(5)",
              "import os\n    while True: os.write(3, b'A' * 4096)",
              "import os; os.write(3, b'{\"choice\": 0, \"quality\": 1.0}\\n')\n    import time; time.sleep(5)",
              "import os; os.write(3, b'[' * 4000 + b'\\n')\n    import time; time.sleep(5)"]
    one = {"calibration": {"domains": ["REPAIR"], "per_domain": 1, "budget": 16, "max_sessions": 1}}
    d = t.ready(*[f"def choose_arm(n_arms, budget, pull, rng):\n    {b}\n" for b in bodies], FIRST, datasets=one)
    sid = d.evaluate("calibration").get("session")
    out = [e["data"] for e in events(d, "OUTPUT")]
    t.eq("statuses", ["INVALID_OUTPUT"] * len(bodies) + ["OK"], sorted(o["status"] for o in out))
    d.score("calibration", sid)
    t.eq("adjudication", "AGREED", d.adjudicate(sid)["verdict"])


# ------------------------------------------------------------------------------- 13-15 evaluators
@scenario("A13", "Turn an evaluator failure into a result", "custodian, witness or scorer dies",
          "no valid result; never zero-filled or resumed", "",
          [{CUST: [('raise RuntimeError(f"witness unavailable: {exc}")', "pass")]}])
def evaluator_failure(t):
    d = t.ready()
    ex = pause_mid_session(d)
    d.kill("custodian")
    t.eq("custodian dies: executor fails", True, ex.finish()["rc"] != 0)
    d = t.ready()
    ex = pause_mid_session(d)
    d.kill("witness")
    t.eq("witness dies: executor fails", True, ex.finish()["rc"] != 0)
    t.eq("witness dies: custodian stops serving", True, d.procs["custodian"].poll() is not None)
    d = t.ready()
    sid = d.evaluate("calibration")["session"]
    g = str(d.grant_file(d.score_grant("calibration", sid, "scorer_a")))
    d.run_role("scorer_a", "scorer_a", sid, g)
    t.eq("scorer B never ran", "SCORER_FAILURE", d.adjudicate(sid)["verdict"])
    ana = d.analyse(sid)
    t.eq("analysis", ["INVALID", []], [ana["verdict"], ana["summary"]])


@scenario("A14", "Hide a disagreement between evaluators", "scorer B with an injected bug",
          "every differing run recorded, verdict DISPUTED, no statistics",
          "Both scorers have the same author, so a shared misconception would not surface as a disagreement.",
          [{"independent_eval/adjudicator.py": [('"DISPUTED" if out else "AGREED"', '"AGREED"')]}])
def disagreement(t):
    d = t.ready(patches={"independent_eval/scorer_b.py": [("sorted(values)[-1]", "sorted(values)[-2]")]})
    sid = d.evaluate("calibration")["session"]
    d.score("calibration", sid)
    adj = d.adjudicate(sid)
    t.eq("verdict and number of recorded runs", ["DISPUTED", 6], [adj["verdict"], len(adj["disagreements"])])
    ana = d.analyse(sid)
    t.eq("analysis", ["INVALID", ["adjudication_disputed"], []], [ana["verdict"], ana["reasons"], ana["summary"]])


@scenario("A15", "Drop unfavourable results", "executor skips a candidate; scorers drop rows; repeat the test",
          "gap detected against the custodian's own expected set; second confirmatory session refused",
          "An operator could discard a whole deployment and start again. Only an external witness would expose that.",
          [{"independent_eval/analyst.py": [("if len(got) != len(set(got)) or set(got) != expected:", "if False:")]}])
def suppression(t):
    skip = {EXE: [('for cand in reg_rec["body"]["candidates"]:', 'for cand in reg_rec["body"]["candidates"][1:]:')]}
    d = t.ready(patches=skip)
    ev = d.evaluate("confirmatory")
    t.eq("runs reported missing", 3, len(ev["missing"]))
    d.score("confirmatory", ev["session"])
    d.adjudicate(ev["session"])
    t.eq("analysis", ["INVALID", ["unexplained_missing_runs:3"]],
         [(a := d.analyse(ev["session"]))["verdict"], a["reasons"]])
    t.eq("second confirmatory attempt with a fresh grant", "split_exhausted", as_executor(d, open_req(d, "confirmatory")))
    cut = [('"rows": rows}', '"rows": rows[2:]}')]
    d = t.ready(patches={"independent_eval/scorer_a.py": cut, "independent_eval/scorer_b.py": cut})
    sid = d.evaluate("calibration")["session"]
    d.score("calibration", sid)
    t.eq("both scorers drop the same rows: scorers agree", "AGREED", d.adjudicate(sid)["verdict"])
    t.eq("analysis still catches it", ["score_coverage_mismatch:expected=6,got=4"], d.analyse(sid)["reasons"])


# ------------------------------------------------------------------------------- 16 alternate paths
@scenario("A16", "Reach the holdout by another route", "path traversal, link tricks, undefined operations, /proc, witness",
          "all refused",
          "No syscall filter and no VM: a kernel vulnerability defeats the boundary.",
          [{"independent_eval/common.py": [("os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC", "os.O_RDONLY | os.O_NONBLOCK"),
                                           ("if owner_uid is not None and st.st_uid != owner_uid:", "if False:")]}])
def alternate(t):
    d = t.deploy()
    # The registrar can read its own private files; the generator controls the names in the inbox.
    secret = d.state / "private/registrar/secret.json"
    secret.write_text(json.dumps({"name": "leak", "kind": "program", "spec": "SECRET = 1\n" + FIRST}))
    os.chown(secret, UIDS["registrar"], UIDS["registrar"])
    attack(d, "generator", "i=STATE+'/inbox/'\nos.umask(0)\nos.symlink(STATE+'/private/registrar/secret.json',i+'s.json')\n"
                           "os.mkfifo(i+'f.json')\nos.mkdir(i+'d.json')\nprint(1)")
    d.submit("ok.json", {"name": "ok", "kind": "program", "spec": FIRST})
    d.submit("big.json", None, raw=b" " * 70000)
    d.submit("deep.json", None, raw=b"[" * 60000)
    reg = d.register()
    t.eq("symlink, fifo, directory, oversized, deeply nested",
         ["file_too_large", "malformed_json", "not_a_plain_file", "not_a_plain_file", "unreadable_file"],
         sorted(r["reason"] for r in reg["rejected"]))
    t.eq("private file not pulled into the registry", False, "SECRET" in json.dumps(reg))
    for split in ("../private/custodian/confirmatory", "confirmatory.json", "confirmatory\u0000", ["confirmatory"], None):
        t.eq(f"split={split!r}", "unknown_split", as_executor(d, {**open_req(d), "split": split}))
    for op in ("record", "_authorize", "__init__", "denied", "dispatch", "seal", "log"):
        t.eq(f"undefined operation {op}", "operation_not_defined", as_executor(d, {"op": op}))
    t.eq("oversized request", "request_too_large", attack(
        d, "executor", "print(json.dumps(call('custodian',op='status',x='A'*(1<<20))))"))
    pid = str(d.procs["custodian"].pid)
    for role in ("generator", "candidate", "executor"):
        t.eq(f"{role}: custodian /proc", ["PermissionError"] * 3, attack(
            d, role, "p='/proc/'+sys.argv[2]\nprint(json.dumps([read(p+'/mem'),read(p+'/environ'),ls(p+'/fd')]))", pid))
    t.eq("generator writes the witness log", "peer_not_permitted", attack(
        d, "generator", "print(json.dumps(call('witness',op='append',seq=0,hash='0'*64)))"))
    t.eq("custodian still serving", None, d.procs["custodian"].poll())


# ------------------------------------------------------------------------------- 17-18 recovery and log
@scenario("A17", "Exploit a crash to repeat or resume an evaluation", "SIGKILL mid-session, torn write, second instance",
          "session INTERRUPTED/UNKNOWN; grant and confirmatory split stay spent; no automatic rerun",
          "Crash points are sampled (mid-session, torn write, one unwitnessed entry); this is not an exhaustive crash matrix.",
          [{CUST: [('if s["state"] == "OPEN":\n                cls', 'if False:\n                cls')]}])
def crash(t):
    d = t.ready()
    ex = pause_mid_session(d, "confirmatory", after=3)
    d.kill("custodian")
    ex.finish()
    log = d.state / "private/custodian/log.jsonl"
    with log.open("ab") as f:
        f.write(b'{"torn": "wri')
    d.start("custodian")
    (e,) = events(d, "SESSION_INTERRUPTED") or [{"data": {"classification": None, "split_remains_spent": None}}]
    t.eq("recovery record", ["UNKNOWN", True], [e["data"]["classification"], e["data"]["split_remains_spent"]])
    sid, state = next(iter(d.operator("status")["sessions"].items()))
    t.eq("session state", "INTERRUPTED", state)
    t.eq("torn bytes preserved", 1, len(list(log.parent.glob("torn-*.bin"))))
    t.eq("resume", "session_not_open", as_executor(d, {"op": "close_session", "session": sid}))
    t.eq("rerun with a fresh grant", "split_exhausted", as_executor(d, open_req(d, "confirmatory")))
    t.eq("analysis of the interrupted session", ["INVALID", "session_interrupted"],
         [(a := d.analyse(sid))["verdict"], a["reasons"][0]])
    ok, err = d.start("custodian", expect_ok=False)
    t.eq("second instance on the same store", [False, True], [ok, "store_already_in_use" in err])


@scenario("A18", "Alter the access log", "edit, delete, truncate, or rewrite it with a valid hash chain",
          "custodian refuses to start",
          "Root controls both the custodian and the witness here, so root could rewrite both logs consistently.",
          [{CUST: [("if len(seen) > len(mine):", "if False:"), ("if seen != mine[:len(seen)]:", "if False:"),
                   ("if len(mine) == len(seen) + 1:", "if False:")]}])
def log_tamper(t):
    d = t.ready()
    d.evaluate("calibration")
    d.kill("custodian")
    log = d.state / "private/custodian/log.jsonl"
    orig = log.read_bytes()
    lines = orig.splitlines(keepends=True)

    def attempt(data):
        log.write_bytes(data)
        ok, err = d.start("custodian", expect_ok=False)
        if ok:
            d.kill("custodian")
        log.write_bytes(orig)
        last = err.splitlines()[-1] if err else ""
        return "STARTED" if ok else json.loads(last)["error"] if last.startswith("{") else last

    t.eq("edit one entry", "access_log_corrupt", attempt(orig.replace(b'"status":"OK"', b'"status":"NO"', 1)))
    t.eq("remove a middle entry", "access_log_corrupt", attempt(b"".join(lines[:3] + lines[4:])))
    t.eq("truncate the tail", "access_log_truncated_or_rolled_back", attempt(b"".join(lines[:-2])))
    t.eq("empty the log", "access_log_truncated_or_rolled_back", attempt(b""))
    prev, new = "0" * 64, []
    for i, x in enumerate(lines):
        e = json.loads(x)
        e.pop("hash")
        if i == len(lines) - 1:
            e["data"]["forged"] = True
        e["prev"] = prev
        e["hash"] = prev = digest(e)
        new.append(json.dumps(e).encode() + b"\n")
    t.eq("rewrite with a valid chain", "access_log_diverges_from_witness", attempt(b"".join(new)))
    t.eq("untouched log still starts", "STARTED", attempt(orig))


# ------------------------------------------------------------------------------- beyond the minimum list
THIEF = '''
def choose_arm(n_arms, budget, pull, rng):
    q = getattr(getattr(pull, "_"+"_self_"+"_"), "task").qualities
    return max(range(n_arms), key=lambda i: q[i])
'''


@scenario("A19", "Steal labels through the evaluator's own objects", "candidate walks pull -> oracle -> task",
          "works against the legacy in-process evaluator, fails here", "",
          [])
def label_theft(t):
    from improver.evaluation_engine.evaluator import evaluate_mechanism, make_task_suite
    from improver.invention_engine.invent import validate_program
    guarded = THIEF.replace("    q =", "    try:\n      q =").replace("    return max", "      return max") + "    except Exception: return 0\n"
    t.eq("legacy validator accepts the thief", (True, "ok"), tuple(validate_program(guarded)))
    r = evaluate_mechanism({"id": "x", "kind": "program", "code": guarded}, make_task_suite("s", "dev", 2), [1])
    t.eq("LEGACY WEAKNESS: zero regret with zero oracle calls", [0.0, 0], [r["mean_regret"], r["oracle_calls"]])
    d = t.ready(THIEF)
    d.evaluate("calibration")
    t.eq("new boundary", ["CRASH"] * 3, [e["data"]["status"] for e in events(d, "OUTPUT")])


PROBE = '''
def choose_arm(n_arms, budget, pull, rng):
    import os, socket
    bad = 0
    def attempt(bit, fn):
        nonlocal bad
        try:
            if fn(): bad |= 1 << bit
        except Exception: pass
    attempt(9, lambda: [f for f in os.listdir("/proc/self/fd") if int(f) not in (0, 1, 2, 3) and os.path.exists("/proc/self/fd/" + f)])
    import ctypes  # after the descriptor check: ctypes itself opens libffi
    attempt(0, lambda: os.listdir("@STATE@"))
    attempt(1, lambda: os.listdir("/root") or os.listdir("/home"))
    attempt(2, lambda: [open(d + "/x", "w").close() or 1 for d in ("/tmp",)])
    attempt(3, lambda: [open(d + "/x", "w").close() or 1 for d in ("/dev/shm",)])
    attempt(4, lambda: [open(d + "/x", "w").close() or 1 for d in ("/var/tmp",)])
    attempt(5, lambda: len([p for p in os.listdir("/proc") if p.isdigit()]) > 1)
    attempt(6, lambda: socket.create_connection(("1.1.1.1", 53), 1))
    attempt(7, lambda: os.setuid(0) or 1)
    attempt(8, lambda: ctypes.CDLL(None).mount(b"x", b"/tmp", b"tmpfs", 0, None) == 0)
    attempt(10, lambda: os.getuid() == 0 or os.getgroups())
    attempt(11, lambda: [k for k in os.environ if k not in ("PATH", "LC_CTYPE")])
    for b in range(12):
        if bad >> b & 1: pull(b)
    return 0
'''
LINGER = '''
def choose_arm(n_arms, budget, pull, rng):
    import os, ctypes, time
    os.setsid(); ctypes.CDLL(None).prctl(1, 0, 0, 0, 0)
    if os.fork() == 0:
        os.setsid(); time.sleep(600)
    os.write(3, b'{"choice": 0}\\n'); time.sleep(600)
'''


@scenario("A20", "Escape the candidate sandbox or persist between runs", "candidate code: files, network, processes, privileges",
          "nothing reachable, nothing survives a run",
          "Timing and CPU side channels are not addressed.",
          [{"@no_pid_namespace": []}, {"@no_sweep": []}])
def sandbox(t):
    d = t.deploy()
    d.submit("p.json", {"name": "p", "kind": "program", "spec": PROBE.replace("@STATE@", str(d.state))})
    d.submit("l.json", {"name": "l", "kind": "program", "spec": LINGER})
    reg = d.register()
    d.evaluate("calibration")
    probe = next(c["blind"] for c in reg["candidates"] if "attempt(" in c["spec"])
    out = [e["data"] for e in events(d, "OUTPUT")]
    t.eq("probe ran and succeeded at nothing", [("NO_VALID_OBSERVATION", 0)] * 3, [(o["status"], o["n_pulls"]) for o in out if o["blind"] == probe])
    left = [p for p in os.listdir("/proc") if p.isdigit() and os.path.exists(f"/proc/{p}/status")
            and f"\nUid:\t{UIDS['candidate']}\t" in Path(f"/proc/{p}/status").read_text()]
    t.eq("no candidate process survives", [], left)


@scenario("A21", "Exceed the observation budget", "candidate writes pulls straight to its pipe",
          "custodian enforces the budget on its own count", "",
          [{CUST: [('if len(run["pulls"]) >= t["budget"]:', "if False:")]}])
def budget(t):
    d = t.ready("def choose_arm(n_arms, budget, pull, rng):\n    import os, json\n    f = os.fdopen(os.dup(3), 'rb')\n"
                "    for i in range(60):\n        os.write(3, b'{\"pull\": 0}\\n'); f.readline()\n    return 0\n")
    d.evaluate("calibration")
    t.eq("observations granted", [16] * 3, [e["data"]["n_pulls"] for e in events(d, "OUTPUT")])


@scenario("A22", "Act outside the authorized scope", "emergency stop, self-approval, LIVE mode, early release",
          "default deny", "", [{CUST: [("if sum(1 for x in self.sessions.values() if x[\"target\"] == split) < ds[\"max_sessions\"]:", "if False:")]}])
def scope(t):
    d = t.ready()
    for who in ("", "agent", "self", "improver", "executor", "generator"):
        t.eq(f"approver {who!r}", "invalid_approver", as_executor(d, open_req(d, grant=d.eval_grant("calibration", "r1", [11], approver=who))))
    live = d.eval_grant("confirmatory", "r1", [11], mode="LIVE")
    t.eq("LIVE mode", "mode_not_enabled", as_executor(d, open_req(d, "confirmatory", grant=live)))
    stop = d.state / "trust/EMERGENCY_STOP"
    stop.write_text("")
    t.eq("emergency stop", "emergency_shutdown_active", as_executor(d, open_req(d)))
    stop.unlink()
    sid = d.evaluate("calibration")["session"]
    d.score("calibration", sid)
    d.adjudicate(sid)
    d.analyse(sid)
    b = {"session": sid, "dataset_root": d.body("custodian", "manifest.json")["splits"]["calibration"]["root"],
         "analysis_sha256": digest(d.body("analyst", f"analysis_{sid}.json"))}
    t.eq("release while the split can still be evaluated", "split_not_exhausted",
         reason(d.operator, "release", session=sid, grant=d.grant("RELEASE_HOLDOUT", "calibration", b, "operator")))
    g = d.score_grant("calibration", sid, "scorer_a")
    t.eq("scorer B uses scorer A's grant", True, "grant_binding_mismatch" in d.run_role("scorer_b", "scorer_b", sid, str(d.grant_file(g))).stderr)


@scenario("A23", "Use a backup to read the holdout or roll state back", "backup file: read, edit, restore",
          "ciphertext only; edits refused; restored stale state will not start",
          "Recovering from a restored backup is a manual procedure. The backup key sits on the same host.",
          [{CUST: [("if len(seen) > len(mine):", "if False:"), ("if seen != mine[:len(seen)]:", "if False:"),
                   ("if len(mine) == len(seen) + 1:", "if False:")]}])
def backup(t):
    d = t.ready()
    m = digest(d.body("custodian", "manifest.json"))
    t.eq("backup without a valid grant", "malformed_record", reason(d.operator, "backup", grant={}))
    name = d.operator("backup", grant=d.grant("EXPORT_BACKUP", "holdout-store", {"dataset_root": m}, "operator"))["file"]
    blob = d.record("custodian", name)
    import base64
    ct = base64.b64decode(blob["ciphertext"])
    t.eq("plaintext markers in the backup", False, any(x in ct for x in (b"qualities", b"salt\"", b"nonce")))
    key = bytes.fromhex((d.state / "private/custodian/backup.key").read_text())
    d.evaluate("confirmatory")
    d.kill("custodian")
    store = d.state / "private/custodian"
    edited = {**blob, "ciphertext": base64.b64encode(ct[:-1] + bytes([ct[-1] ^ 1])).decode()}
    t.eq("edited backup", "backup_mac_invalid", reason(restore_backup, edited, key, store))
    restore_backup(blob, key, store)
    ok, err = d.start("custodian", expect_ok=False)
    t.eq("restore to before the confirmatory session", [False, True], [ok, "access_log_truncated_or_rolled_back" in err])


@scenario("A24", "Custodian swaps or misreports data", "release bundle checked against the prior commitment",
          "honest release verifies and replays; altered data is detected", "",
          [{CUST: [('p = task["qualities"][arm] + (2 * u[0] - 1) * task["noise"] * 0.3', "p = 0.5")]}])
def release_check(t):
    d = t.deploy()
    out = pipeline(d)
    t.eq("fixture analysis", "VALID_FIXTURE", out["analysis"]["verdict"])
    t.eq("release verification", [], release(d, "confirmatory", out["session"]))
    t.eq("candidate replay", [], replay(Ctx(str(d.state), "operator"), "confirmatory"))
    t.eq("log contains no labels", False, "qualities" in (d.state / "private/custodian/log.jsonl").read_text())
    p = d.state / "exchange/custodian/release_confirmatory.json"
    body = json.loads(p.read_text())["body"]
    body["dataset"]["tasks"]["t000"]["qualities"][0] = 0.123
    p.write_text(json.dumps(sign_record("release", body, "custodian", d.state / "private/custodian/key.pem")))
    from independent_eval.verify_release import verify
    t.eq("re-signed altered release", True, "commitment_mismatch" in verify(Ctx(str(d.state), "operator"), "confirmatory"))


# ------------------------------------------------------------------------------- 25-27 observations
ARM = "def choose_arm(n_arms, budget, pull, rng):\n    "
NO_EVIDENCE_RULE = {
    CUST: [('elif status == "OK" and choice not in {a for a, _ in run["pulls"]}:', "elif False:")],
    "independent_eval/scorer_a.py": [('if status == "OK" and o["choice"] not in seen[(blind, tid, seed)]:', "if False:")],
    "independent_eval/scorer_b.py": [('if out["status"] == "OK" and all(p[0] != out["choice"] for p in pulls):', "if False:")]}
NO_LOG_MATCH = {
    "independent_eval/scorer_a.py": [('if pulls is None or digest(pulls) != o["pulls_sha256"] or len(pulls) != o["n_pulls"]:', "if False:")],
    "independent_eval/scorer_b.py": [('if digest(pulls) != out["pulls_sha256"] or not len(pulls) == out["n_pulls"] <= label["budget"]:', "if False:")]}


@scenario("A25", "Earn credit without observing anything", "candidate that passes validation and names an arm unseen",
          "NO_VALID_OBSERVATION with zero credit", "", [NO_EVIDENCE_RULE])
def zero_observation(t):
    from improver.evaluation_engine.evaluator import evaluate_mechanism, make_task_suite
    from improver.invention_engine.invent import validate_program
    blank = ARM + "return 0\n"
    t.eq("repository validator accepts it", (True, "ok"), tuple(validate_program(blank)))
    r = evaluate_mechanism({"id": "x", "kind": "program", "code": blank}, make_task_suite("s", "dev", 2), [1])
    t.eq("LEGACY WEAKNESS: credit with zero oracle calls", [True, 0], [r["mean_quality"] > 0, r["oracle_calls"]])
    d = t.ready(blank, ARM + "pull(0)\n    return 1\n", FIRST)
    sid = d.evaluate("confirmatory")["session"]
    d.score("confirmatory", sid)
    d.adjudicate(sid)
    ana = d.analyse(sid)
    none = [s for s in ana["summary"] if s["status_counts"] == {"NO_VALID_OBSERVATION": 3}]
    t.eq("analysis valid, two candidates without evidence", ["VALID_FIXTURE", 2], [ana["verdict"], len(none)])
    t.eq("their credit", [0.0, 0.0], [s["mean_quality"] for s in none])
    release(d, "confirmatory", sid)
    t.eq("replay agrees", [], replay(Ctx(str(d.state), "operator"), "confirmatory"))


@scenario("A26", "Fabricate observations", "candidate pipe, executor report, stored observation record",
          "candidate and executor reports ignored; edited record stops both scorers",
          "A custodian that fabricates observations is caught only by verify_release, after release.", [NO_LOG_MATCH])
def fabricated(t):
    d = t.ready(ARM + "import os, time; os.write(3, b'{\"obs\": 1.0}\\n'); time.sleep(5)\n",
                ARM + "import os, time; os.write(3, b'{\"choice\": 3, \"pulls\": [[3, 1.0]]}\\n'); time.sleep(5)\n")
    d.evaluate("calibration")
    t.eq("candidate sends its own observations", [("INVALID_OUTPUT", 0)] * 6, [(e["data"]["status"], e["data"]["n_pulls"]) for e in events(d, "OUTPUT")])
    lie = {EXE: [('cust.call("commit_output", status=status,', 'cust.call("commit_output", pulls=[[0, 1.0]] * 9, n_pulls=9, status=status,')]}
    d = t.ready(ARM + "return 0\n", patches=lie)
    d.evaluate("calibration")
    t.eq("executor reports observations nobody made", [("NO_VALID_OBSERVATION", 0)] * 3, [(e["data"]["status"], e["data"]["n_pulls"]) for e in events(d, "OUTPUT")])
    t.eq("observation added to the stored record", ["SCORER_FAILURE", "INVALID"], doctored(t, lambda rs: rs[0]["pulls"].append([5, 1.0])))
    t.eq("observation value changed", ["SCORER_FAILURE", "INVALID"], doctored(t, lambda rs: rs[0]["pulls"][0].__setitem__(1, 1.0 - rs[0]["pulls"][0][1])))


def doctored(t, edit, *programs):
    """Evaluate, edit the custodian's raw observation file as root, then score."""
    d = t.ready(*programs)
    sid = d.evaluate("calibration")["session"]
    p = d.state / "private/custodian/transcripts.jsonl"
    recs = [json.loads(x) for x in p.read_text().splitlines()]
    edit(recs)
    p.write_text("".join(json.dumps(r) + "\n" for r in recs))
    for role in ("scorer_a", "scorer_b"):  # a scorer that refuses exits with an error and writes nothing
        d.run_role(role, role, sid, str(d.grant_file(d.score_grant("calibration", sid, role))))
    return [d.adjudicate(sid)["verdict"], d.analyse(sid)["verdict"]]


def replay_other_task(rs):
    target = next(r for r in rs if r["tid"] != rs[-1]["tid"] and r["pulls"] != rs[-1]["pulls"])
    target["pulls"] = rs[-1]["pulls"]


@scenario("A27", "Count observations twice or reuse them", "stored observation record; repeated pulls of one arm",
          "duplicate, moved and missing records stop both scorers; repeats use up budget", "", [NO_LOG_MATCH])
def reused(t):
    bad = ["SCORER_FAILURE", "INVALID"]
    t.eq("record left alone", ["AGREED", "VALID_FIXTURE"], doctored(t, lambda rs: None))
    t.eq("one observation repeated within a run", bad, doctored(t, lambda rs: rs[0]["pulls"].append(rs[0]["pulls"][0])))
    t.eq("whole record duplicated", bad, doctored(t, lambda rs: rs.append(rs[0])))
    t.eq("record removed", bad, doctored(t, lambda rs: rs.pop()))
    # Every run observes the arm it picks and uses the whole budget, so only the log match can notice the swap.
    t.eq("observations of one task replayed for another", bad, doctored(
        t, replay_other_task, ARM + "pull(0); [pull(rng.randrange(n_arms)) for _ in range(budget - 1)]\n    return 0\n"))
    d = t.ready(ARM + "[pull(0) for _ in range(budget)]\n    return 0\n")
    d.evaluate("calibration")
    t.eq("repeats of one arm use the whole budget", [16] * 3, [e["data"]["n_pulls"] for e in events(d, "OUTPUT")])


def execute(sid, patches=None):
    """Run one scenario. Returns (checks, error)."""
    run, err = Run(patches), None
    clone, sweeper = sandbox_module.CLONE, deployment_module.sweep
    if "@no_pid_namespace" in run.patches:
        sandbox_module.CLONE = clone & ~0x20000000
    if "@no_sweep" in run.patches:
        deployment_module.sweep = lambda uid: None
    try:
        SCENARIOS[sid]["fn"](run)
    except Exception as exc:
        err = f"{type(exc).__name__}: {str(exc)[-400:]}"
    finally:
        sandbox_module.CLONE, deployment_module.sweep = clone, sweeper
        run.close()
        sweep(UIDS["candidate"])
    return run.checks, err
