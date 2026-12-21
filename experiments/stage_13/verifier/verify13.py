#!/usr/bin/env python3
"""Independent Verifier for a Stage 13 Run (forked from verify12.py; the interpreter, oracle, Ed25519 and ledger
checks are unchanged; Stage 13 checks added). Stage 13 additions:
  * clean tree recorded BEFORE the output directory was created (Stage 12 defect fixed in run13.py);
  * inheritance-channel audit: D/E inherit nothing; F's primitives are never donor/validated Phase A content;
  * independent re-scoring of EVERY Phase B per-generation incumbent and start program on the two unseen-domain
    test suites, and recomputation of the preregistered successful-cycle endpoint from the raw lineage records;
  * recomputation of P1, S1-S6 mean differences, R1 count and the F1 functional-ablation verdicts with the
    verifier's own interpreter.
Usage:  python3 -I verify13.py RUN_DIR [--repo REPO] [--allow-smoke] [--workers N]

Original Stage 12 docstring:
100% Independent Verifier for a Stage 12 Run.
Does NOT import any Stage 11 or Stage 12 code (src/, run12.py, auth12.py, core12.py, search12.py).

Usage:
  python3 -I verify12.py RUN_DIR [--repo REPO] [--allow-smoke]

Independently re-implements from the written specification:
  1. Preregistration integrity (committed in run's git HEAD, hash matches, clean tree, ancestor of HEAD).
  2. Ed25519 authorization grant signature + bound prereg hash + hash-chained auth ledger verification.
  3. Hash-chain integrity of EVERY Phase A and Phase B DSL lineage checkpoint.
  4. Phase B solution-reset verification: proves every Phase B lineage started from reset baseline
     incumbent and elites (no first-order solution carryover from Phase A).
  5. Untouched test-salt isolation: test salt never appears in any Phase A or Phase B lineage artifact.
  6. Independent CRN oracle + DSL interpreter re-scoring of ALL Phase A & Phase B DSL final incumbents
     and fixed DSL baselines across T_orig, T_budget, T_transfer, T_transfer_b36, T_unseen_stress
     (exact floating-point match within 1e-12 required).
  7. Equal-compute verification across ALL Phase A arms (incl. LEGACY & S11_ORIG) and ALL Phase B arms.
  8. Exact recalculation of Phase A (H1-H5), Phase B second-order (H6-H10), and H11 gate-calibration counts.
"""
import hashlib
import json
import math
import random
import subprocess
import sys
from pathlib import Path

# Independent stdlib-only RFC 8032 Ed25519 verifier (zero third-party or src/ imports)
_P = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, -1, _P)) % _P
_I = pow(2, (_P - 1) // 4, _P)
_BY = (4 * pow(5, -1, _P)) % _P
_xx = (_BY * _BY - 1) * pow(_D * _BY * _BY + 1, -1, _P) % _P
_BX = pow(_xx, (_P + 3) // 8, _P)
if (_BX * _BX - _xx) % _P != 0:
    _BX = (_BX * _I) % _P
if _BX % 2 != 0:
    _BX = _P - _BX
_B = (_BX % _P, _BY % _P, 1, (_BX * _BY) % _P)


def _ed_add(P1, P2):
    X1, Y1, Z1, T1 = P1
    X2, Y2, Z2, T2 = P2
    A, B = ((Y1 - X1) * (Y2 - X2)) % _P, ((Y1 + X1) * (Y2 + X2)) % _P
    C, D = (2 * _D * T1 * T2) % _P, (2 * Z1 * Z2) % _P
    E, F, G, H = (B - A) % _P, (D - C) % _P, (D + C) % _P, (B + A) % _P
    return ((E * F) % _P, (G * H) % _P, (F * G) % _P, (E * H) % _P)


def _ed_mul(Q, s):
    R = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            R = _ed_add(R, Q)
        Q = _ed_add(Q, Q)
        s >>= 1
    return R


def _ed_enc(P):
    zi = pow(P[2], -1, _P)
    x, y = (P[0] * zi) % _P, (P[1] * zi) % _P
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _ed_dec(b):
    v = int.from_bytes(b, "little")
    y, sign = v & ((1 << 255) - 1), v >> 255
    xx = (y * y - 1) * pow(_D * y * y + 1, -1, _P) % _P
    x = pow(xx, (_P + 3) // 8, _P)
    if (x * x - xx) % _P != 0:
        x = (x * _I) % _P
    if (x * x - xx) % _P != 0:
        raise ValueError("not_on_curve")
    if (x & 1) != sign:
        x = _P - x
    return (x, y, 1, (x * y) % _P)


def ed25519_verify(pub, msg, sig):
    if len(pub) != 32 or len(sig) != 64:
        return False
    try:
        A, R, S = _ed_dec(pub), _ed_dec(sig[:32]), int.from_bytes(sig[32:], "little")
        if S >= _L:
            return False
        k = int.from_bytes(hashlib.sha512(sig[:32] + pub + msg).digest(), "little") % _L
        return _ed_enc(_ed_mul(_B, S)) == _ed_enc(_ed_add(R, _ed_mul(A, k)))
    except Exception:
        return False

run = Path(sys.argv[1]).resolve()
repo = Path(sys.argv[sys.argv.index("--repo") + 1]).resolve() if "--repo" in sys.argv else Path(__file__).resolve().parents[3]
allow_smoke = "--allow-smoke" in sys.argv
sys.path.insert(0, str(repo))
from improver.evaluation_engine.evaluator import make_task  # noqa: E402

R = json.loads((run / "RESULTS.json").read_text())
P = json.loads((run / "prereg_frozen.json").read_text())
checks = []


def check(name, ok, detail=""):
    checks.append({"check": name, "ok": bool(ok), "detail": detail})


def sid(*parts):
    return int.from_bytes(hashlib.sha256("|".join(map(str, parts)).encode()).digest()[:8], "big")


def h_canon(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


# ------------------------------------------------------------------ independent CRN oracle + DSL interpreter
class Oracle:
    def __init__(self, task, seed):
        self.t, self.seed, self.used, self.st = task, seed, 0, {}

    def pull(self, a):
        assert self.used < self.t.budget
        self.used += 1
        r = self.st.setdefault(a, random.Random(sid("obs", self.t.uid, self.seed, a)))
        q = self.t.qualities[a]
        p = min(1.0, max(0.0, q + r.uniform(-self.t.noise, self.t.noise) * 0.3))
        return 1.0 if r.random() < p else 0.0


def ev(e, env, lib, n):
    k = e[0]
    if k == "c":
        return [float(e[1])] * n
    if k == "f":
        return env[e[1]]
    if k == "L":
        return ev(lib[e[1]], env, lib, n)
    a = [ev(x, env, lib, n) for x in e[1:]]
    fn = {
        "add": lambda x, y: x + y, "sub": lambda x, y: x - y, "mul": lambda x, y: x * y,
        "div": lambda x, y: x / y if abs(y) > 1e-9 else x, "min": min, "max": max,
        "sqrt": lambda x: math.sqrt(abs(x)), "log": lambda x: math.log1p(abs(x)), "neg": lambda x: -x,
        "inv": lambda x: 1.0 / x if abs(x) > 1e-9 else 0.0, "ifpos": lambda x, y, z: y if x > 0 else z,
    }[k]
    out = [fn(*vals) for vals in zip(*a)]
    return [x if math.isfinite(x) else 0.0 for x in out]


def text(e):
    if e[0] == "c":
        return repr(round(float(e[1]), 4))
    if e[0] in ("f", "L"):
        return e[1]
    return e[0] + "(" + ", ".join(text(x) for x in e[1:]) + ")"


def play(prog, task, seed):
    n, B = task.n, task.budget
    o = Oracle(task, seed)
    rng = random.Random(sid("algo", task.uid, seed))
    lib = prog.get("lib_used", {})
    ts_needed = "ts" in text(prog["S"]) or any("ts" in text(v) for v in lib.values())
    P_ = [0] * n
    W = [0.0] * n

    def env(t):
        m = [(W[i] + 1.0) / (P_[i] + 2.0) for i in range(n)]
        d = {
            "m": m, "p": [float(x) for x in P_], "w": W[:],
            "t": [float(t + 1)] * n, "r": [float(B - t)] * n, "B": [float(B)] * n, "n": [float(n)] * n,
            "u": [rng.random() for _ in range(n)],
            "sd": [math.sqrt(m[i] * (1.0 - m[i]) / (P_[i] + 1.0)) for i in range(n)],
        }
        d["ts"] = [rng.betavariate(W[i] + 1.0, P_[i] - W[i] + 1.0) for i in range(n)] if ts_needed else m
        return d

    for t in range(B):
        s = ev(prog["S"], env(t), lib, n)
        best_i = 0
        for j in range(1, n):
            if s[j] > s[best_i]:
                best_i = j
        P_[best_i] += 1
        W[best_i] += o.pull(best_i)
    f = ev(prog["F"], env(B), lib, n)
    cand = [i for i in range(n) if P_[i] > 0] or [0]
    choice = cand[0]
    for j in cand[1:]:
        if (f[j], P_[j]) > (f[choice], P_[choice]):
            choice = j
    return task.qualities[choice] / max(task.qualities)


def build_suites():
    t = P["test"]
    return {
        "T_orig": ([make_task(d, t["salt"], "test_orig", i, t["orig_budget"]) for d in ("REPAIR", "MATH", "CAUSAL") for i in range(t["orig_per_domain"])], t["orig_seeds"]),
        "T_budget": ([make_task(d, t["salt"], "test_budget", i, t["budget_budget"]) for d in ("REPAIR", "MATH", "CAUSAL") for i in range(t["budget_per_domain"])], t["budget_seeds"]),
        "T_transfer": ([make_task(d, t["salt"], "test_transfer", i, t["transfer_budget"]) for d in ("SCHED", "ROUTE") for i in range(t["transfer_per_domain"])], t["transfer_seeds"]),
        "T_transfer_b36": ([make_task(d, t["salt"], "test_transfer_b36", i, t["transfer_b36_budget"]) for d in ("SCHED", "ROUTE") for i in range(t["transfer_b36_per_domain"])], t["transfer_b36_seeds"]),
        "T_unseen_stress": (
            [make_task(d, t["salt"], "stress_tr14", i, 14) for d in ("SCHED", "ROUTE") for i in range(t["stress_per_domain"])]
            + [make_task(d, t["salt"], "stress_or48", i, 48) for d in ("REPAIR", "MATH", "CAUSAL") for i in range(t["stress_per_domain"])],
            t["stress_seeds"],
        ),
    }


# ------------------------------------------------------------------ 1. preregistration integrity
meta = R["meta"]
smoke = bool(meta.get("smoke"))
if smoke and not allow_smoke:
    check("not a smoke run", False, "smoke run")
head = meta["git_head"]
blob = subprocess.run(["git", "-C", str(repo), "show", f"{head}:experiments/stage_13/prereg/PREREGISTRATION.json"], capture_output=True)
check("prereg file exists in run commit", blob.returncode == 0 or smoke, head)
if blob.returncode == 0:
    check("prereg hash recorded == committed prereg", hashlib.sha256(blob.stdout).hexdigest() == meta["prereg_sha256"])
check("run tree clean (frozen code), checked before output was created", ((meta["git_dirty"] is False) and meta.get("git_dirty_checked_before_output_created") is True) or smoke, f"git_dirty={meta['git_dirty']}")
anc = subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", head, "HEAD"])
check("run commit is ancestor of repository HEAD", anc.returncode == 0)

# ------------------------------------------------------------------ 2. Ed25519 grant + ledger integrity
grant = json.loads((run / "grant_used.json").read_text())
pub_raw = bytes.fromhex((run / "authority_pubkey.hex").read_text().strip())
gbody = {k: v for k, v in grant.items() if k != "signature"}
sig_msg = json.dumps(gbody, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
sig_ok = (
    ed25519_verify(pub_raw, sig_msg, bytes.fromhex(grant["signature"]))
    and (grant["prereg_sha256"] == meta["prereg_sha256"])
    and (grant["issuer_fpr"] == hashlib.sha256(pub_raw).hexdigest()[:16])
)
check("Ed25519 authorization grant signature & prereg binding valid", sig_ok, grant.get("grant_id", ""))

gsha = h_canon(grant)
led_lines = [ln for ln in (run / "auth_ledger.jsonl").read_text().splitlines() if ln.strip()]
prev_l = "LEDGER_GENESIS:" + gsha
led_ok = True
led_slots = {}
led_runs = 0
for idx, ln in enumerate(led_lines):
    rec = json.loads(ln)
    b = {k: v for k, v in rec.items() if k != "hash"}
    if rec.get("seq") != idx or rec.get("prev_hash") != prev_l or h_canon(b) != rec.get("hash"):
        led_ok = False
        break
    prev_l = rec["hash"]
    if rec.get("event") == "COMMIT_GEN":
        s = rec["detail"]["slot"]
        if s in led_slots:
            led_ok = False
            break
        led_slots[s] = rec["detail"]["checkpoint_hash"]
        led_runs += int(rec["detail"]["oracle_runs"])
exp_slots = P["replicates"] * (len(P["phase_a"]["arms"]) * P["phase_a"]["G"] + len(P["phase_b"]["arms"]) * P["phase_b"]["G"])
check("auth ledger hash chain valid, duplicate-free & within grant budget",
      led_ok and len(led_slots) == exp_slots and led_runs <= int(grant["max_oracle_runs"]),
      f"commits={len(led_slots)}/{exp_slots}, runs={led_runs}/{grant['max_oracle_runs']}")

# ------------------------------------------------------------------ 3. lineage hash chains, Phase B reset & test-salt isolation
R_n = P["replicates"]
test_salt = P["test"]["salt"]
leak = False
chains_ok = 0
chains_expected = 0
phase_b_reset_ok = True
SEEDS_CANON = {
    "greedy": ["f", "m"],
    "thompson": ["f", "ts"],
    "ucb1": ["add", ["f", "m"], ["mul", ["c", 1.0], ["sqrt", ["div", ["log", ["f", "t"]], ["add", ["f", "p"], ["c", 1.0]]]]]],
}

for phase_name in ("phase_a", "phase_b"):
    pcfg = P[phase_name]
    for arm in pcfg["arms"]:
        for rep in range(R_n):
            d = run / "lineages" / phase_name / arm / f"rep{rep}"
            for jf in d.glob("*.json"):
                if test_salt in jf.read_text():
                    leak = True
            if arm == "LEGACY":
                continue
            chains_expected += 1
            c0 = json.loads((d / "G0.json").read_text())
            prev = c0["prev_hash"]
            ok = prev.startswith("GENESIS:")
            for g in range(pcfg["G"]):
                c = json.loads((d / f"G{g}.json").read_text())
                body = {k: v for k, v in c.items() if k != "hash"}
                ok &= (c["prev_hash"] == prev) and (h_canon(body) == c["hash"])
                # Also reconcile checkpoint hash with auth ledger
                slot = f"{phase_name}|{arm}|rep{rep}|G{g}"
                ok &= (led_slots.get(slot) == c["hash"])
                prev = c["hash"]
            fin = json.loads((d / "FINAL.json").read_text())
            ok &= (fin["final_hash"] == prev) and (fin["incumbent"] == c["state"]["incumbent"])
            if phase_name == "phase_b":
                # Verify Phase B started from reset baseline solution (incumbent at G0 if not retained == seed!)
                sp = pcfg["start_programs_by_rep"][rep % len(pcfg["start_programs_by_rep"])]
                if not c0["record"]["retained"]:
                    phase_b_reset_ok &= (c0["state"]["incumbent"]["S"] == SEEDS_CANON[sp] and c0["state"]["incumbent"]["F"] == ["f", "m"])
                phase_b_reset_ok &= (fin["start_program"] == sp)
            chains_ok += int(ok)

check("all Phase A & Phase B DSL lineage hash chains valid & ledger-reconciled",
      chains_ok == chains_expected, f"{chains_ok}/{chains_expected} chains")
check("Phase B lineages verified reset to baseline start program (no solution carryover)", phase_b_reset_ok)
check("untouched test salt absent from all Phase A & Phase B lineage artifacts", not leak)

# ------------------------------------------------------------------ 4. equal compute
comp_a, comp_b = set(), set()
for arm in P["phase_a"]["arms"]:
    for rep in range(R_n):
        d = run / "lineages/phase_a" / arm / f"rep{rep}"
        if arm == "LEGACY":
            gens = json.loads((d / "FINAL.json").read_text())["generations"]
            comp_a.add(sum(g["compute_runs"] for g in gens))
        else:
            comp_a.add(sum(json.loads((d / f"G{g}.json").read_text())["record"]["compute_runs"] for g in range(P["phase_a"]["G"])))
for arm in P["phase_b"]["arms"]:
    for rep in range(R_n):
        d = run / "lineages/phase_b" / arm / f"rep{rep}"
        comp_b.add(sum(json.loads((d / f"G{g}.json").read_text())["record"]["compute_runs"] for g in range(P["phase_b"]["G"])))
check("equal compute across all Phase A arms & replicates", len(comp_a) == 1, sorted(comp_a))
check("equal compute across all Phase B arms & replicates", len(comp_b) == 1, sorted(comp_b))

# ------------------------------------------------------------------ 5. inheritance-channel audit (independent)
def canon_subtrees(e, lib, out):
    if e[0] == "L" and e[1] in lib:
        return canon_subtrees(lib[e[1]], lib, out)
    if e[0] in ("c", "f", "L"):
        x = [e[0], e[1]] if e[0] != "c" else ["c", round(float(e[1]), 4)]
        out.add(json.dumps(x))
        return x
    x = [e[0]] + [canon_subtrees(y, lib, out) for y in e[1:]]
    out.add(json.dumps(x))
    return x


validated = set()
for gfile in (run / "lineages" / "phase_a").glob("*/rep*/G*.json"):
    c = json.loads(gfile.read_text())
    lib = c["state"].get("library", {})
    for p in [c["state"]["incumbent"]] + c["state"].get("elites", []):
        for key in ("S", "F"):
            canon_subtrees(p[key], lib, validated)
    for v in lib.values():
        canon_subtrees(v, lib, validated)
chan_ok, chan_detail = True, []
for rep in range(R_n):
    for arm in P["phase_b"]["arms"]:
        g0 = json.loads((run / "lineages/phase_b" / arm / f"rep{rep}" / "G0.json").read_text())["state"]
        origins = g0.get("lib_origin", {})
        if arm in ("B13_NONE_ADAPT", "B13_NONE_FROZEN", "B13_META"):
            if any(o.startswith("inherited:") or o.startswith("placebo:") for o in origins.values()):
                chan_ok = False; chan_detail.append(f"{arm} rep{rep}: inherited library present")
        if arm in ("B13_NONE_ADAPT", "B13_NONE_FROZEN", "B13_LIB_FROZEN") and "inherited_updates" in (g0.get("meta") or {}):
            chan_ok = False; chan_detail.append(f"{arm} rep{rep}: inherited process memory present")
        if arm == "B13_SCRAMBLED":
            if any(o.startswith("inherited:") for o in origins.values()):
                chan_ok = False; chan_detail.append(f"SCRAMBLED rep{rep}: donor provenance")
            for name, o in origins.items():
                if o.startswith("placebo:"):
                    tmp = set()
                    e = canon_subtrees(g0["library"][name], {}, tmp)
                    if json.dumps(e) in validated:
                        chan_ok = False; chan_detail.append(f"SCRAMBLED rep{rep}: {name} equals validated Phase A content")
check("inheritance channels: D/E/B inherit no library, D/E/C no process memory, F has no donor or validated content",
      chan_ok and R.get("contamination_audit_ok") is True, chan_detail[:5] or f"{len(validated)} validated subtrees indexed")

# ------------------------------------------------------------------ 6. independent re-scoring (finals: 5 suites; Phase B per-generation incumbents: unseen suites)
from multiprocessing import get_context  # noqa: E402
Pool = get_context("fork").Pool
suites = build_suites()
W = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 6


def score_job(job):
    pid, prog, snames = job
    out = {}
    for sname in snames:
        tasks, seeds = suites[sname]
        scores = [play(prog, t, s) for t in tasks for s in seeds]
        out[sname] = (sum(scores) / len(scores), hashlib.sha256(json.dumps([round(x, 12) for x in scores]).encode()).hexdigest(), scores)
    return pid, out


need = {}
G_b = P["phase_b"]["G"]
for phase_name in ("phase_a", "phase_b"):
    for arm in P[phase_name]["arms"]:
        for rep in range(R_n):
            d = run / "lineages" / phase_name / arm / f"rep{rep}"
            fq = json.loads((d / "FINAL.json").read_text())["incumbent"]
            need.setdefault(fq["id"], [fq, set()])[1].update(suites)
            if phase_name == "phase_b":
                for g in range(G_b):
                    q = json.loads((d / f"G{g}.json").read_text())["state"]["incumbent"]
                    need.setdefault(q["id"], [q, set()])[1].update(["T_transfer", "T_transfer_b36"])
jobs = [(pid, q, sorted(sn)) for pid, (q, sn) in sorted(need.items())]
for k, S_expr in SEEDS_CANON.items():
    jobs.append(("SEED:" + k, {"S": S_expr, "F": ["f", "m"], "lib_used": {}}, list(suites)))
with Pool(W) as pool:
    scored = dict(pool.map(score_job, jobs, chunksize=2))
mism = 0
for pid, out in scored.items():
    for sname, (mv, sha, _) in out.items():
        if pid.startswith("SEED:"):
            if abs(mv - R["fixed_baselines"]["dsl_" + pid[5:]][sname]) > 1e-12:
                mism += 1
        elif pid not in R["test_means"] or abs(mv - R["test_means"][pid][sname]) > 1e-12 or sha != R["test_scores_sha256"][pid][sname]:
            mism += 1
check("independent re-scoring: all finals (5 suites), every Phase B per-generation incumbent and start programs (unseen suites)",
      mism == 0, f"{len(jobs)} programs, {mism} mismatches")

# ------------------------------------------------------------------ 7. recompute the preregistered successful-cycle endpoint from raw records
def shape(e):
    if e[0] == "c":
        return ["c"]
    if e[0] in ("f", "L"):
        return list(e)
    return [e[0]] + [shape(x) for x in e[1:]]


def unseen(pid):
    o = scored[pid]
    return 0.5 * (o["T_transfer"][0] + o["T_transfer_b36"][0])


seed_id = {}
for k, S_expr in SEEDS_CANON.items():
    seed_id[k] = "SEED:" + k
nsucc = {}
for arm in P["phase_b"]["arms"]:
    nsucc[arm] = []
    for rep in range(R_n):
        d = run / "lineages/phase_b" / arm / f"rep{rep}"
        sp = P["phase_b"]["start_programs_by_rep"][rep % len(P["phase_b"]["start_programs_by_rep"])]
        prev_prog, prev_score = {"S": SEEDS_CANON[sp], "F": ["f", "m"]}, unseen("SEED:" + sp)
        keys, n = [], 0
        for g in range(G_b):
            c = json.loads((d / f"G{g}.json").read_text())
            cur = c["state"]["incumbent"]
            rec = c["record"]
            cur_score = unseen(cur["id"])
            if rec["retained"] and rec.get("cycle"):
                wk = rec.get("weakness") or {}
                ok_ = (rec["cycle"]["weakness"] not in keys and bool(wk.get("statement")) and bool(wk.get("default_target"))
                       and (shape(cur["S"]) != shape(prev_prog["S"]) or shape(cur["F"]) != shape(prev_prog["F"]))
                       and cur_score - prev_score > 0 and g < G_b - 1)
                if ok_:
                    keys.append(rec["cycle"]["weakness"]); n += 1
            prev_prog, prev_score = cur, cur_score
        nsucc[arm].append(n)
ok_e = all(nsucc[a] == R["descriptive_phase_b"][a]["successful_cycles_per_rep"] for a in nsucc)
check("successful-cycle endpoint recomputed independently from raw lineage records", ok_e, {a: sum(v) for a, v in nsucc.items()})

mu = lambda xs: sum(xs) / len(xs)  # noqa: E731
pdiff = lambda a, b: mu([x - y for x, y in zip(nsucc[a], nsucc[b])])  # noqa: E731
exp = {"P1": pdiff("B13_FULL", "B13_NONE_ADAPT"), "S1_FULL_vs_SCRAMBLED_placebo": pdiff("B13_FULL", "B13_SCRAMBLED"),
       "S2_META_vs_NONE_ADAPT_process_knowledge": pdiff("B13_META", "B13_NONE_ADAPT"),
       "S3_LIB_FROZEN_vs_NONE_FROZEN_library_knowledge": pdiff("B13_LIB_FROZEN", "B13_NONE_FROZEN"),
       "S4_NONE_ADAPT_vs_NONE_FROZEN_within_lineage_process_adaptation": pdiff("B13_NONE_ADAPT", "B13_NONE_FROZEN"),
       "S5_P_ge2_cycles_FULL_vs_NONE_ADAPT": mu([float(x >= 2) - float(y >= 2) for x, y in zip(nsucc["B13_FULL"], nsucc["B13_NONE_ADAPT"])])}
fins = [json.loads((run / "lineages/phase_b/B13_FULL" / f"rep{r}" / "FINAL.json").read_text())["incumbent"]["id"] for r in range(R_n)]
bfb = max(0.5 * (v["T_transfer"] + v["T_transfer_b36"]) for v in R["fixed_baselines"].values())
exp["S6_FULL_unseen_transfer_vs_best_fixed"] = mu([unseen(f) for f in fins]) - bfb
got = {"P1": R["P1_primary"]["mean_diff"], **{k: R["secondary_holm"][k]["mean_diff"] for k in exp if k != "P1"}}
check("P1 and S1-S6 mean differences recomputed", all(abs(exp[k] - got[k]) < 1e-9 for k in exp), {k: round(v, 5) for k, v in exp.items()})
k2 = sum(1 for x in nsucc["B13_FULL"] if x >= 2)
check("R1 repeatability count recomputed", k2 == R["R1_repeatability"]["k_lineages_ge2_successful_cycles"], f"{k2}/{R_n}")

# ------------------------------------------------------------------ 8. F1 functional inheritance: independent ablation with the verifier's interpreter
def repl(e, prim, cst):
    if e[0] == "L" and e[1] == prim:
        return ["c", cst]
    if e[0] in ("c", "f", "L"):
        return e
    return [e[0]] + [repl(x, prim, cst) for x in e[1:]]


def abl_job(job):
    q, prim, cst = job
    tasks, seeds = suites["T_transfer"]
    base = [play(q, t, s) for t in tasks for s in seeds]
    a = [play(dict(q, S=repl(q["S"], prim, cst), F=repl(q["F"], prim, cst)), t, s) for t in tasks for s in seeds]
    return max(abs(x - y) for x, y in zip(base, a))


refs = []
for arm in ("B13_FULL", "B13_LIB_FROZEN"):
    for rep in range(R_n):
        for c in R["cycles_phase_b"][f"{arm}|{rep}"]:
            if c["successful"]:
                q = json.loads((run / "lineages/phase_b" / arm / f"rep{rep}" / f"G{c['generation']}.json").read_text())["state"]
                txt = json.dumps([q["incumbent"]["S"], q["incumbent"]["F"]])
                for prim in sorted(k for k, o in q["lib_origin"].items() if o.startswith("inherited:") and f'"{k}"' in txt):
                    refs.append((q["incumbent"], prim))
ajobs = [(q, prim, cst) for q, prim in refs for cst in P["analysis"]["ablation_constants"]]
with Pool(W) as pool:
    mads = pool.map(abl_job, ajobs, chunksize=2) if ajobs else []
nc = len(P["analysis"]["ablation_constants"])
func = sum(1 for i in range(len(refs)) if all(m > 0 for m in mads[i * nc:(i + 1) * nc]))
check("F1 functional-inheritance verdicts recomputed by independent ablation",
      len(refs) == R["F1_functional_inheritance"]["inherited_primitive_references_in_successful_cycles"] and func == R["F1_functional_inheritance"]["functional"],
      f"{func}/{len(refs)} functional")

gv_raw = R["gate_calibration_raw"]
ok_g = (sum(1 for x in gv_raw["null"] if x["clustered_bonf_retain"]) == R["G1_gate_calibration"]["clustered_bonf_false_retains"]
        and sum(1 for x in gv_raw["positive"] if x["retained"]) == R["G1_gate_calibration"]["positive_retains"])
check("G1 gate calibration counts recomputed", ok_g)

all_ok = all(c["ok"] for c in checks)
print(json.dumps({"verdict": "PASS" if all_ok else "FAIL", "n_checks": len(checks),
                  "failed": [c for c in checks if not c["ok"]], "checks": checks}, indent=1, default=str))
sys.exit(0 if all_ok else 1)
