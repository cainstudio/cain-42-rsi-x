"""Adversarial tests of the verdict logic: start from evidence where everything passes, break one condition at a time, and require the right verdict to fall."""
import copy, sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); from closure19 import verdicts, OK
import json; C = json.loads((Path(__file__).resolve().parents[1] / "prereg.json").read_text()); n = bad = 0
def ck(nm, x):
    global n, bad; n += 1; bad += not x; print("ok  " if x else "FAIL", nm)
R = {"decisions": {q["name"]: OK for q in C["contrasts"]}, "contrasts": {"NULL AA-A": {"ci99": [-.001, .001]}, "P1": {"mean_b": .03}, "P3": {"diff": .005}}, "compute": {k: {"ops_per_lineage_relative_to_G0": 1.0} for k in ("A", "C", "E")}}
Q = {"verdict": "QUALIFIED"}; K = {k: True for k in ("first_order_g0_gain_ci99_above_0", "engine_generated_motif_in_final_genomes", "limitation_recorded_before_experiment", "protocol_followed", "recalculation", "reproduction", "integrity")}
def run(dec=None, k=None, q=None, aa=None):
    r, kk = copy.deepcopy(R), dict(K, **(k or {})); r["decisions"].update(dec or {}); r["contrasts"]["NULL AA-A"]["ci99"] = aa or [-.001, .001]; return verdicts(r, q or Q, kk)
ck("all evidence passes: INTERNAL CRITERIA MET", run()["overall"] == "INTERNAL CRITERIA MET"); NO, SM = "NOT SUPPORTED", "SUPPORTED, BELOW SMALLEST EFFECT OF INTEREST"
for bad_ in (NO, SM, "CONTRADICTED", "NOT EVALUABLE"):
    z = run({"P3": bad_}); ck(f"P3 {bad_}: second order NOT ESTABLISHED and overall NOT CLOSED", z["verdicts"]["second_order_improvement"] == "NOT ESTABLISHED" and z["overall"] == "NOT CLOSED")
r_ = copy.deepcopy(R); r_["contrasts"]["P3"]["diff"] = .001; z = verdicts(r_, Q, K); ck("P3 below 4% of G0 gain: NOT CLOSED", z["overall"] == "NOT CLOSED" and z["verdicts"]["second_order_improvement"] == "NOT ESTABLISHED")
z = run({"C-FD": NO}); ck("not better than a drifting controller: NOT CLOSED", z["overall"] == "NOT CLOSED")
z = run({"C-FT": NO}); ck("not better than a hand-tuned improver: scope is limited in words", "NOT past" in z["verdicts"]["second_order_scope"])
for t in ("TS-T0", "Cx4-Ex4"): ck(f"{t} cannot rescue a failed P3", run({"P3": NO, t: OK})["overall"] == "NOT CLOSED")
for p in ("P1", "P2", "C-H", "C-H2", "C-H3"): z = run({p: NO}); ck(f"{p} failed: second order NOT ESTABLISHED, not CLOSED", z["verdicts"]["second_order_improvement"] == "NOT ESTABLISHED" and z["overall"] != "INTERNAL CRITERIA MET")
for t in ("T:T2_size", "T:T3_budget", "T:T4_reward", "T:T5_far"): z = run({t: NO}); ck(f"{t} failed: transfer transition missing, not CLOSED", not z["transitions"]["5 transfer (shifted families and different problems)"] and z["overall"] != "INTERNAL CRITERIA MET")
for t in ("ABL library", "ABL scrambled"): z = run({t: NO}); ck(f"{t} failed: invention not SUPPORTED, not CLOSED", z["verdicts"]["invention"] != OK and z["overall"] != "INTERNAL CRITERIA MET")
z = run(k={"engine_generated_motif_in_final_genomes": False}); ck("only copied or near-copied motifs: invention not SUPPORTED, not CLOSED", z["verdicts"]["invention"] != OK and z["overall"] != "INTERNAL CRITERIA MET")
z = run({"ABL " + g: NO for g in ("proposal", "vocab", "alloc", "gate", "rule", "library")}); ck("no ablation matters: inheritance and causal attribution fall, NOT CLOSED", z["verdicts"]["functional_inheritance"] == NO and z["verdicts"]["causal_attribution"] == NO and z["overall"] == "NOT CLOSED")
z = run({**{f"G{i}-G{i-1}": NO for i in range(2, 9)}, "LATE": NO}); ck("no later generation improves: repeated cycle falls, NOT CLOSED", z["verdicts"]["repeated_cycle"] == NO and z["overall"] == "NOT CLOSED")
z = run(aa=[.001, .002]); ck("A/A control fires: no positive primary verdict, NOT CLOSED", z["verdicts"]["second_order_improvement"] == "NOT ESTABLISHED" and z["overall"] == "NOT CLOSED")
z = run(q={"verdict": "PARTIAL"}); ck("statistics not QUALIFIED: NOT CLOSED", z["overall"] == "NOT CLOSED")
for k in K: z = run(k={k: False}); ck(f"{k} = False: not CLOSED or first-order verdict falls", z["overall"] != "INTERNAL CRITERIA MET" or (k == "first_order_g0_gain_ci99_above_0" and z["verdicts"]["first_order_improvement"] == NO))
for k in ("recalculation", "reproduction", "integrity"): ck(f"{k} failed: NOT CLOSED", run(k={k: False})["overall"] == "NOT CLOSED")
ck("external replication can never be set from inside", run()["verdicts"]["independent_external_replication"] == "NOT ESTABLISHED")
try: verdicts(R, Q, {}); ck("missing evidence flags are refused", False)
except KeyError: ck("missing evidence flags are refused", True)
# closure matrix: words must follow the evidence
import matrix20 as MX
def mx(dec=None, k=None): r = copy.deepcopy(R); r["decisions"].update(dec or {}); kk = dict(K, **(k or {})); return {m["criterion"]: m["status"] for m in MX.matrix(verdicts(r, Q, kk), r, kk)["matrix"]}
z = mx(); ck("matrix, everything passes: only external replication and priority OPEN, only real-world NOT TESTABLE, rest VERIFIED", {c for c, s in z.items() if s == "OPEN"} == {"Independent external replication", "Priority review for any 'first' claim"} and {c for c, s in z.items() if s == "NOT TESTABLE"} == {"Real-world transfer"} and all(s in ("VERIFIED", "OPEN", "NOT TESTABLE") for s in z.values()))
z = mx({"P3": NO}); ck("matrix, P3 failed: second order FAILED", z["Second-order improvement (P3 and its conditions)"] == "FAILED")
z = mx({"P1": SM}); ck("matrix, small P1: PARTIAL, not VERIFIED", z["Better than G0 (P1)"] == "PARTIAL")
z = mx({"QUARTER 3": NO}); ck("matrix, one quarter without gain: compounding FAILED", z["Sustained compounding"] == "FAILED")
z = mx({"MECH noCross": NO}); ck("matrix, unsupported mechanism: FAILED", z["Mechanism: noCross"] == "FAILED")
z = mx({"P2": "NOT EVALUABLE"}); ck("matrix, not evaluable: OPEN", z["Better than compute-matched B (P2)"] == "OPEN")
z = mx(k={"integrity": False}); ck("matrix, broken integrity: FAILED", z["Evidence integrity"] == "FAILED")
full = lambda dec=None: (lambda r: MX.matrix(verdicts(r, Q, K), r, K)["full_closure"])({**copy.deepcopy(R), "decisions": {**R["decisions"], **(dec or {})}})
ck("everything internal passes: still not CLOSED without external replication", full() == "INTERNAL CRITERIA MET, AWAITING EXTERNAL REPLICATION")
ck("P3, a compounding quarter or C-H failing: full closure NOT CLOSED", all(full({x: NO}) == "NOT CLOSED" for x in ("P3", "QUARTER 4", "C-H", "TS-TM", "C-FT")))
ck("one unneeded mechanism does not decide closure", full({"MECH noFilter": NO}).startswith("INTERNAL"))
z = run({"P2": NO}); ck("P2 failed: not even PARTIALLY CLOSED", z["overall"] == "NOT CLOSED")
ck("any quarter without a supported gain: not CLOSED", all(run({f"QUARTER {i}": NO})["overall"] != "INTERNAL CRITERIA MET" for i in range(1, 5)))
r_ = copy.deepcopy(R); r_["contrasts"].update({"P1": {"missing": "x"}, "P3": {"missing": "x"}, "NULL AA-A": {"missing": "x"}}); r_["decisions"].update({"P1": "NOT EVALUABLE", "P3": "NOT EVALUABLE"}); ck("missing primary contrasts give NOT CLOSED, not a crash", verdicts(r_, Q, K)["overall"] == "NOT CLOSED")
import tempfile, hashlib; from checks19 import blind_ok; t_ = Path(tempfile.mkdtemp()); (t_ / "r").write_text("x"); B_ = {"rows_sha256": hashlib.sha256(b"x").hexdigest(), "rows_total": 5, "rows_checked": 5, "mismatches": 0, "rows_breaking_shared_seed_design": 0}
def bl(**k): (t_ / "b").write_text(json.dumps({**B_, **k})); return blind_ok(t_ / "b", t_ / "r")
ck("blind re-scoring: full clean run passes; partial, mismatching, other-rows and absent runs fail", bl() and not any((bl(rows_checked=4), bl(mismatches=1), bl(rows_sha256="0"), bl(rows_total=0, rows_checked=0), blind_ok(t_ / "none", t_ / "r"))))
for t in ("TM-T0", "TS-TM", "N4-N0", "N8-N4"): z = run({t: NO}); ck(f"{t} failed: repeated cycle and compounding fall", z["verdicts"]["repeated_cycle"] != OK and z["verdicts"]["sustained_compounding"] == "NOT ESTABLISHED" and z["overall"] != "INTERNAL CRITERIA MET")
z = run({"P2": NO}); ck("loses to compute-matched B: not a better improver", z["verdicts"]["improver_improvement_equal_deployment_compute"] != OK)
r_ = copy.deepcopy(R); r_["contrasts"]["NULL AA-A"]["ci99"] = [.001, .002]; z = verdicts(r_, Q, K); m_ = {q["criterion"]: q["status"] for q in MX.matrix(z, r_, K)["matrix"]}; free = {"Statistical qualification", "Limitation recorded before each test", "Frozen protocol followed", "Recalculation by a second implementation", "Re-execution from seeds", "Evidence integrity"}
ck("loud A/A control: only transition 1 remains, no mechanism counts, no contrast-based matrix row is VERIFIED or PARTIAL", [k_ for k_, x_ in z["transitions"].items() if x_] == ["1 limitation"] and not z["verdicts"]["mechanisms_with_a_supported_causal_contribution"] and not [k_ for k_, x_ in m_.items() if x_ in ("VERIFIED", "PARTIAL") and k_ not in free])
import run19; from checks19 import attempts_ok, compute_ok, salt_ok; from meta19 import Ledger
def lg(p, *recs, **h): q = Ledger(p, 9, h); [q.write(x) for x in recs]; q.f.close()
def att(ev, keep=(), edit=None, bad=None):
    d = Path(tempfile.mkdtemp()); (d / "train_rep0.jsonl").write_text("x"); h = hashlib.sha256(b"x").hexdigest()
    for e in ev: run19.attempt(d, event=e, what="train_rep0", **({"sha256": h} if e == "end" else {}))
    for k_ in keep: lg(d / f"failed_train_rep0_{k_}.jsonl", *(bad or [])) if bad != "" else (d / f"failed_train_rep0_{k_}.jsonl").write_text("")
    if edit: edit(d / "attempts.jsonl")
    try: return attempts_ok(d, ["train_rep0"])
    except AssertionError: return False
ck("attempt log: one clean run and one documented crash pass", att(["start", "end"]) and att(["start", "start", "end"], [1]))
ck("attempt log: hidden retry, second completed run, unfinished run, deleted line and missing log fail", not any((att(["start", "start", "end"]), att(["start", "end", "start", "end"], [1]), att(["start"]), att(["start", "start", "end"], [1], lambda p: p.write_text("\n".join(p.read_text().splitlines()[1:]) + "\n")), attempts_ok(t_, ["train_rep0"]))))
ck("attempt log: empty failed ledger, and a finished run put aside as failed, fail", not att(["start", "start", "end"], [1], bad="") and not att(["start", "start", "end"], [1], bad=[{"type": "final", "arm": "NONMETA"}]))
def sl(rand="ab" * 32, rnd=5, hdr=None):
    d = Path(tempfile.mkdtemp()); sg = "cd" * 48; b = {"round": 5, "signature": sg, "randomness": hashlib.sha256(bytes.fromhex(sg)).hexdigest()}; C_ = {"train_round": rnd}; s = run19.train_salt(b, {"train_round": 5}, b"pre")
    (d / "train_beacon.json").write_text(json.dumps({**b, **({} if rand is None else {"randomness": rand} if rand != "ab" * 32 else {})})); lg(d / "train_rep0.jsonl", train_salt=hdr or s); return salt_ok(d, C_, b"pre")
ck("training salt: right round passes; wrong round, altered random value, other salt, unset round fail", sl() and not any((sl(rnd=6), sl(rand="ee" * 32), sl(hdr="S20-TRAIN-lucky"), sl(rnd=0))))
from checks19 import beacons_ok; fx = json.loads((Path(__file__).resolve().parent / "beacon_fixture.json").read_text()); ph = hashlib.sha256(b"p").hexdigest()
def bk(edit=None, key=None):
    d = Path(tempfile.mkdtemp()); z = {**fx, **(edit or {})}; (d / "train_beacon.json").write_text(json.dumps(z)); (d / "beacon.json").write_text(json.dumps(fx)); return beacons_ok(d, d, {"train_round": fx["round"]}, {"round": fx["round"]}, ph, key or hashlib.sha256(bytes.fromhex(fx["randomness"]) + bytes.fromhex(ph)).hexdigest())
fs = fx["signature"][:-2] + ("00" if fx["signature"][-2:] != "00" else "01")
ck("beacons: real drand round passes; self-made signature with a matching hash, and a wrong family key, fail", bk() and not bk({"signature": fs, "randomness": hashlib.sha256(bytes.fromhex(fs)).hexdigest()}) and not bk(key="00" * 32))
def cr(runs=100., used=10, tr=1000., ops=1., rops=5.): (t_ / "rows").write_text(json.dumps({"family": 1}) + "\n" + json.dumps(["C", 0, "f", 0, .1, runs, rops]) + "\n"); return compute_ok(t_ / "rows", [{"used": used, "runs": tr, "ops": ops}], C, {"C": 1})
ck("compute: within budget passes; lineage overrun, training overrun, impossible or missing accounting fail", cr() and not any((cr(runs=C["lineage_budget"] + 1), cr(used=C["T"] + 1), cr(tr=1e12), cr(ops=0), cr(runs=0), cr(runs=None), cr(rops=0), compute_ok(t_ / "rows", [], C, {"C": 1}), compute_ok(t_ / "rows", [{"used": 10, "runs": 1000., "ops": 1.}], C, {"C": 10}))))
from checks19 import repro_ok
def rp(drop=(), **ch): z = {**{f"train_rep{r}": {"identical": True, "compared": 5} for r in range(C["replicates"])}, **{f"family_{i}": {"identical": True, "compared": 5} for i in range(2 * len(C["strata"]))}, **ch}; [z.pop(k) for k in drop]; return repro_ok({"pass": True, "pieces": z}, C)
ck("re-execution: complete passes; one replicate missing, one differing, one empty, one family missing, flag without pieces fail", rp() and not any((rp(["train_rep3"]), rp(train_rep3={"identical": False, "compared": 5}), rp(train_rep3={"identical": True, "compared": 0}), rp(train_rep3=None), rp(["family_1"]), repro_ok({"pass": True}, C))))
# no criterion may pass on the strength of another one: everything else passes, its own tests fail
own = {"Better than G0 (P1)": ["P1"], "Better than compute-matched B (P2)": ["P2"], "Better than the tuned fixed baselines H, H2, H3": ["C-H3"], "Invention by the engine": ["ABL library"], "Causal inheritance across generations": ["ABL " + g for g in ("proposal", "vocab", "alloc", "gate", "rule", "library")], "Causal contribution of inherited edits": ["ABL " + g for g in ("proposal", "vocab", "alloc", "gate", "rule", "library")], "Second-order improvement (P3 and its conditions)": ["P3"], "Better than a hand-set fixed controller": ["C-FT"], "Final improver makes better improvers than the halfway one": ["TS-TM"], "Halfway improver makes better improvers than G0": ["TM-T0"], "From an evolved improver, halfway improver makes a better next one than G0": ["N4-N0"], "From an evolved improver, final improver makes a better next one than the halfway one": ["N8-N4"], "Sustained compounding": ["QUARTER 2"], "Repeated cycle": ["LATE"], "Held-out transfer, shifted synthetic families": ["T:T3_budget"], "Held-out transfer, different synthetic problems": ["T:T5_far"]}
ck(f"{len(own)} criteria: none is VERIFIED when only its own tests fail", all(mx({n_: NO for n_ in ns})[c_] != "VERIFIED" for c_, ns in own.items()))
ck("every contrast-based criterion is in that list", {c_ for c_, s_ in mx({q["name"]: NO for q in C["contrasts"]}).items() if s_ != "VERIFIED" and not c_.startswith(("Mechanism: ", "Real-world", "Independent external", "Priority"))} == set(own))
print(f"{n} checks, {bad} failed"); sys.exit(bad > 0)
