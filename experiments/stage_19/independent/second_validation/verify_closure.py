"""Recompute the closure verdicts from raw evidence with separately written logic. NOT blind: closure19.py was read. Stdlib, no campaign imports.
usage: verify_closure.py PREREG.json MY_VERIFY.json MY_RESCORE.json QUALIFICATION.json REPRO.json FINAL_ROUND.json FINAL_LEDGER.jsonl STAGE_DIR CLOSURE.json|- OUT.json TRAIN_LEDGERS..."""
import sys, json, hashlib; from pathlib import Path
pre, V, S, Q, RP, FR, FL, D, CL, OUT, *TR = sys.argv[1:]; J = lambda p: json.loads(Path(p).read_text()); sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
v, s, C = J(V), J(S), J(pre); c = v["contrasts"]; full = lambda n: c[n].get("verdict") == "SUPPORTED"; any_ = lambda n: str(c[n].get("verdict")).startswith("SUPPORTED"); st = {x["check"]: x["status"] for x in v["checks"]}
aa = c["NULL AA-A"]; quiet = "ci99" in aa and aa["ci99"][0] <= 0 <= aa["ci99"][1]; comp = ["ABL "+g for g in ("proposal", "vocab", "alloc", "gate", "rule", "library")]; later = [f"G{i+1}-G{i}" for i in range(1, 8) if any_(f"G{i+1}-G{i}")]
heads = [json.loads(open(p).readline())["body"] for p in [*TR, FL]]; anc = J(FR)["training_sha256"]; pub = {p: sha(Path(D)/p) for p in anc}
no_fail = "FAIL" not in {x for k, x in st.items() if k != "published contrasts, Holm p and verdicts reproduce"}
rel = C.get("sesoi_relative_P3", 0); so = full("P3") and c["P3"]["diff"] >= rel*c["P1"]["mean_b"] and ("C-FD" not in c or full("C-FD"))          # P3 absolute, P3 relative to G0's mean gain, better than a drifting controller
band = [v["first_order_G0"][x] for x in C["strata"][:4]]
step = {"1 limitation": st.get("each cycle's hypothesis was recorded immediately before its test, cycles in order") == "PASS" and st.get("all training arms finished") == "PASS",
 "2 invention": full("ABL library") and full("ABL scrambled") and v["invention_flag"]["at_least_half"],
 "3 test": quiet and J(Q)["verdict"] == "QUALIFIED" and all(h["prereg_sha256"] == sha(pre) for h in heads) and len(TR) == C["replicates"] and pub == anc,
 "4 validated improvement": full("P1") and quiet, "5 transfer": all(full("T:"+x) for x in C["strata"][1:5]), "6 functional inheritance": any(map(full, comp)) and bool(later),
 "7 improved improver": full("P2"), "8 improves improvement better": so, "9 repeat": full("LATE") and bool(later)}
sound = s["mismatches"] == 0 and s["rows_breaking_shared_seed_design"] == 0 and s["rows_checked"] == s["rows_total"] and st.get("published contrasts, Holm p and verdicts reproduce") == "PASS" and bool(J(RP).get("pass")) and no_fail and st.get("final ledger chain and rows hash") == "PASS"
core = all(step[k] for k in ("3 test", "4 validated improvement", "6 functional inheritance", "8 improves improvement better")); overall = "CLOSED" if sound and all(step.values()) else "PARTIALLY CLOSED" if sound and core else "NOT CLOSED"
o = {"transitions": step, "missing": [k for k, x in step.items() if not x], "evidence_sound": sound, "second_order": "SUPPORTED (INTERNAL)" if quiet and full("P1") and full("P2") and so else "NOT ESTABLISHED", "second_order_scope": None if not so else "past a hand-tuned fixed improver" if "C-FT" in c and full("C-FT") else "past its own starting point only", "P3_relative_to_G0_gain": c["P3"].get("diff", 0)/c["P1"]["mean_b"] if c["P1"].get("mean_b") else None, "overall": overall, "invention": v["invention_flag"], "G0_gain_by_stratum": v["first_order_G0"], "external_replication": "NOT ESTABLISHED"}
if CL != "-":
    z = J(CL); o["campaign_overall"] = z["overall"]; a = {k[0]: x for k, x in z["transitions"].items()}; b = {k[0]: x for k, x in step.items()}; o["disagreements"] = [k for k in b if a.get(k) != b[k]]+(["overall"] if z["overall"] != overall else [])
Path(OUT).write_text(json.dumps(o, indent=1)); print(json.dumps(o, indent=1)); sys.exit(bool(o.get("disagreements")))
