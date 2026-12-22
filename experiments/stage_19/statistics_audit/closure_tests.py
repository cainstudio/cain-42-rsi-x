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
ck("all evidence passes: CLOSED", run()["overall"] == "CLOSED"); NO, SM = "NOT SUPPORTED", "SUPPORTED, BELOW SMALLEST EFFECT OF INTEREST"
for bad_ in (NO, SM, "CONTRADICTED", "NOT EVALUABLE"):
    z = run({"P3": bad_}); ck(f"P3 {bad_}: second order NOT ESTABLISHED and overall NOT CLOSED", z["verdicts"]["second_order_improvement"] == "NOT ESTABLISHED" and z["overall"] == "NOT CLOSED")
r_ = copy.deepcopy(R); r_["contrasts"]["P3"]["diff"] = .001; z = verdicts(r_, Q, K); ck("P3 below 4% of G0 gain: NOT CLOSED", z["overall"] == "NOT CLOSED" and z["verdicts"]["second_order_improvement"] == "NOT ESTABLISHED")
z = run({"C-FD": NO}); ck("not better than a drifting controller: NOT CLOSED", z["overall"] == "NOT CLOSED")
z = run({"C-FT": NO}); ck("not better than a hand-tuned improver: scope is limited in words", "NOT past" in z["verdicts"]["second_order_scope"])
for t in ("TS-T0", "Cx4-Ex4"): ck(f"{t} cannot rescue a failed P3", run({"P3": NO, t: OK})["overall"] == "NOT CLOSED")
for p in ("P1", "P2", "C-H"): z = run({p: NO}); ck(f"{p} failed: second order NOT ESTABLISHED, not CLOSED", z["verdicts"]["second_order_improvement"] == "NOT ESTABLISHED" and z["overall"] != "CLOSED")
for t in ("T:T2_size", "T:T3_budget", "T:T4_reward", "T:T5_far"): z = run({t: NO}); ck(f"{t} failed: transfer transition missing, not CLOSED", not z["transitions"]["5 transfer (shifted families and different problems)"] and z["overall"] != "CLOSED")
for t in ("ABL library", "ABL scrambled"): z = run({t: NO}); ck(f"{t} failed: invention not SUPPORTED, not CLOSED", z["verdicts"]["invention"] != OK and z["overall"] != "CLOSED")
z = run(k={"engine_generated_motif_in_final_genomes": False}); ck("only copied or near-copied motifs: invention not SUPPORTED, not CLOSED", z["verdicts"]["invention"] != OK and z["overall"] != "CLOSED")
z = run({"ABL " + g: NO for g in ("proposal", "vocab", "alloc", "gate", "rule", "library")}); ck("no ablation matters: inheritance and causal attribution fall, NOT CLOSED", z["verdicts"]["functional_inheritance"] == NO and z["verdicts"]["causal_attribution"] == NO and z["overall"] == "NOT CLOSED")
z = run({**{f"G{i}-G{i-1}": NO for i in range(2, 9)}, "LATE": NO}); ck("no later generation improves: repeated cycle falls, NOT CLOSED", z["verdicts"]["repeated_cycle"] == NO and z["overall"] == "NOT CLOSED")
z = run(aa=[.001, .002]); ck("A/A control fires: no positive primary verdict, NOT CLOSED", z["verdicts"]["second_order_improvement"] == "NOT ESTABLISHED" and z["overall"] == "NOT CLOSED")
z = run(q={"verdict": "PARTIAL"}); ck("statistics not QUALIFIED: NOT CLOSED", z["overall"] == "NOT CLOSED")
for k in K: z = run(k={k: False}); ck(f"{k} = False: not CLOSED or first-order verdict falls", z["overall"] != "CLOSED" or (k == "first_order_g0_gain_ci99_above_0" and z["verdicts"]["first_order_improvement"] == NO))
for k in ("recalculation", "reproduction", "integrity"): ck(f"{k} failed: NOT CLOSED", run(k={k: False})["overall"] == "NOT CLOSED")
ck("external replication can never be set from inside", run()["verdicts"]["independent_external_replication"] == "NOT ESTABLISHED")
try: verdicts(R, Q, {}); ck("missing evidence flags are refused", False)
except KeyError: ck("missing evidence flags are refused", True)
print(f"{n} checks, {bad} failed"); sys.exit(bad > 0)
