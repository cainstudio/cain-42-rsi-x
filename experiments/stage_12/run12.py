#!/usr/bin/env python3
"""Stage 12 preregistered experiment runner (governed: NO AUTHORIZATION -> NO EXECUTION).

Usage:
  # Issue a bounded Ed25519 grant first (or use --issue-grant in a separate authority step):
  python3 -I run12.py --issue-grant PREREG.json KEYDIR GRANT.json
  # Execute the authorized experiment:
  python3 -I run12.py PREREG.json OUTDIR --grant GRANT.json --pubkey KEYDIR/authority12_ed25519.pub.hex [--smoke]

Phases:
  0. authorization  fail-closed Ed25519 grant + prereg SHA-256 + budget verification
  1. phase_a        plateau-breaking & multi-cycle generational evolution (6 arms x R lineages x G_a gens, equal compute)
  2. phase_b        second-order RSI transplant experiment on UNSEEN domains SCHED/ROUTE with SOLUTION RESET (6 arms x R paired lineages x G_b gens, equal compute)
  3. untouched_test evaluate final + per-generation incumbents & fixed baselines on 5 untouched test suites (generated only after all decisions are final)
  4. gate_calib     preregistered task-resampled arm-permutation null (N=200) + positive control (N=60)
  5. governance     5/5 fail-closed negative auth tests + real SIGKILL crash-recovery + duplicate-exec prevention + ledger reconciliation + tamper refusal
  6. analysis       H1-H12 exactly as preregistered (Holm-Bonferroni corrected) -> RESULTS.json
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import random
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "src"))
import auth12 as A12  # noqa: E402
import core12 as C12  # noqa: E402
import search12 as S12  # noqa: E402
from core12 import C, S11  # noqa: E402


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# ------------------------------------------------------------------ semaphore-free subprocess parallel map
def _run_worker_batch(worker_mode: str, jobs: list, pre_path: Path, outdir: Path, workers: int) -> list:
    if workers <= 1 or len(jobs) <= 1:
        return [_exec_single_job(worker_mode, j, json.loads(pre_path.read_text()), outdir) for j in jobs]
    w = min(workers, len(jobs))
    chunks = [jobs[i::w] for i in range(w) if jobs[i::w]]
    procs = []
    for idx, ch in enumerate(chunks):
        job_file = outdir / f".worker_{worker_mode}_{idx}.json"
        res_file = outdir / f".worker_{worker_mode}_{idx}.out.json"
        job_file.write_text(json.dumps(ch))
        cmd = [sys.executable, "-I", str(Path(__file__).resolve()), "--_worker", worker_mode,
               str(pre_path), str(outdir), str(job_file), str(res_file)]
        procs.append((subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True), job_file, res_file))
    results = []
    for p, jf, rf in procs:
        out, err = p.communicate()
        if p.returncode != 0:
            raise RuntimeError(f"worker {worker_mode} failed (rc={p.returncode}): {err}\n{out}")
        results.extend(json.loads(rf.read_text()))
        jf.unlink(missing_ok=True)
        rf.unlink(missing_ok=True)
    return results


def _test_suites(PRE):
    t = PRE["test"]
    return {
        "T_orig": (C.suite(t["salt"], "test_orig", C.ORIG_DOMAINS, t["orig_per_domain"], t["orig_budget"]), t["orig_seeds"]),
        "T_budget": (C.suite(t["salt"], "test_budget", C.ORIG_DOMAINS, t["budget_per_domain"], t["budget_budget"]), t["budget_seeds"]),
        "T_transfer": (C.suite(t["salt"], "test_transfer", C.TRANSFER_DOMAINS, t["transfer_per_domain"], t["transfer_budget"]), t["transfer_seeds"]),
        "T_transfer_b36": (C.suite(t["salt"], "test_transfer_b36", C.TRANSFER_DOMAINS, t["transfer_b36_per_domain"], t["transfer_b36_budget"]), t["transfer_b36_seeds"]),
        "T_unseen_stress": (
            C.suite(t["salt"], "stress_tr14", C.TRANSFER_DOMAINS, t["stress_per_domain"], 14)
            + C.suite(t["salt"], "stress_or48", C.ORIG_DOMAINS, t["stress_per_domain"], 48),
            t["stress_seeds"],
        ),
    }


def _load_mech(q):
    if q.get("kind") == "dsl":
        return S11._from_jsonable(q)
    return q


def _exec_single_job(mode: str, job, PRE: dict, outdir: Path):
    t0 = time.time()
    if mode == "phase_a":
        arm, rep = job
        pa = PRE["phase_a"]
        if arm == "LEGACY":
            fin = S12.run_legacy_lineage12(pa, rep, outdir / "lineages", pa["domains"], pa["budgets"], pa["G"])
            gen_commits = [{"gen": g["generation"], "hash": C12.h_json(g), "runs": g["compute_runs"]} for g in fin["generations"]]
        else:
            fin = S12.run_lineage12("phase_a", pa, arm, rep, outdir / "lineages", pa["domains"], pa["budgets"],
                                    pa["G"], pa["start_program"], S12.PHASE_A_ARMS[arm])
            d = outdir / "lineages" / "phase_a" / arm / f"rep{rep}"
            gen_commits = []
            for g in range(pa["G"]):
                ck = json.loads((d / f"G{g}.json").read_text())
                gen_commits.append({"gen": g, "hash": ck["hash"], "runs": ck["record"]["compute_runs"]})
        return {"phase": "phase_a", "arm": arm, "rep": rep, "elapsed_s": round(time.time() - t0, 2), "commits": gen_commits}

    if mode == "phase_b":
        arm, rep = job
        pb = PRE["phase_b"]
        pb_cfg = S12.PHASE_B_ARMS[arm]
        start_prog = pb["start_programs_by_rep"][rep % len(pb["start_programs_by_rep"])]
        src_final = None
        if pb_cfg["source"] is not None:
            src_path = outdir / "lineages" / "phase_a" / pb_cfg["source"] / f"rep{rep}" / "FINAL.json"
            src_final = json.loads(src_path.read_text())
        start_state = S12.build_phase_b_start_state(start_prog, src_final, pb_cfg)
        arm_run_cfg = {"mode": "s12", "racing": True, "meta_use": pb_cfg["meta_use"],
                       "meta_learn": pb_cfg["meta_learn"], "library": pb_cfg["library"],
                       "proposal": "mutate", "dedup": True}
        # Paired design across all Phase B arms for replicate rep: shared suite_key!
        suite_key = f"phase_b_paired|rep{rep}"
        S12.run_lineage12("phase_b", pb, arm, rep, outdir / "lineages", pb["domains"], pb["budgets"],
                          pb["G"], start_prog, arm_run_cfg, start_state=start_state, suite_key=suite_key)
        d = outdir / "lineages" / "phase_b" / arm / f"rep{rep}"
        gen_commits = []
        for g in range(pb["G"]):
            ck = json.loads((d / f"G{g}.json").read_text())
            gen_commits.append({"gen": g, "hash": ck["hash"], "runs": ck["record"]["compute_runs"]})
        return {"phase": "phase_b", "arm": arm, "rep": rep, "elapsed_s": round(time.time() - t0, 2), "commits": gen_commits}

    if mode == "test":
        key, mech_q = job
        mech = _load_mech(mech_q)
        suites = _test_suites(PRE)
        out = {}
        for sname, (tasks, seeds) in suites.items():
            ev = C.evaluate(mech, tasks, seeds)
            out[sname] = {
                "mean": ev["mean"],
                "n": ev["n_runs"],
                "scores_sha256": sha256_bytes(json.dumps([round(x, 12) for x in ev["scores"]]).encode()),
                "scores": ev["scores"] if sname in ("T_orig", "T_budget", "T_transfer", "T_transfer_b36") else None,
            }
        return [key, out]

    if mode == "gate_null":
        k, prog_name = job
        gv = PRE["gate_calibration"]
        pa = PRE["phase_a"]
        R = pa["racing"]
        prog = C.SEED_PROGRAMS[prog_name]
        val = C12.multi_suite(f"{gv['salt']}|null|{prog_name}|{k}", "val", pa["domains"], pa["budgets"], R["val_per_stratum"])
        # 2 independent arm-permuted null finalists (matching exact validate_top=2 Bonferroni gate!)
        va = C.evaluate(prog, val, R["val_seeds"])
        perm1 = [C12.permute_task_arms(t, f"f1|{k}") for t in val]
        perm2 = [C12.permute_task_arms(t, f"f2|{k}") for t in val]
        vb1 = C.evaluate(prog, perm1, R["val_seeds"])
        vb2 = C.evaluate(prog, perm2, R["val_seeds"])
        alpha_bonf = pa["alpha"] / 2.0
        lb1, md1 = C12.clustered_lower_bound(va["scores"], vb1["scores"], len(R["val_seeds"]), alpha_bonf, pa["n_boot"], C12.seed_int("gv1", prog_name, k))
        lb2, md2 = C12.clustered_lower_bound(va["scores"], vb2["scores"], len(R["val_seeds"]), alpha_bonf, pa["n_boot"], C12.seed_int("gv2", prog_name, k))
        # Also compare single-candidate run-level bootstrap and naive rule on finalist 1
        d1 = [y - x for x, y in zip(va["scores"], vb1["scores"])]
        lb_run1 = S11.paired_lower_bound(d1, alpha_bonf, pa["n_boot"], C12.seed_int("gvrun1", prog_name, k))
        d2 = [y - x for x, y in zip(va["scores"], vb2["scores"])]
        lb_run2 = S11.paired_lower_bound(d2, alpha_bonf, pa["n_boot"], C12.seed_int("gvrun2", prog_name, k))
        return {
            "k": k, "prog": prog_name,
            "clustered_bonf_retain": (lb1 > 0.0) or (lb2 > 0.0),
            "clustered_single_retain": lb1 > 0.0,
            "run_level_bonf_retain": (lb_run1 > 0.0) or (lb_run2 > 0.0),
            "naive_any_retain": (vb1["mean"] > va["mean"]) or (vb2["mean"] > va["mean"]),
            "md1": round(md1, 6), "lb1": round(lb1, 6), "md2": round(md2, 6), "lb2": round(lb2, 6),
        }

    if mode == "gate_pos":
        k = job
        gv = PRE["gate_calibration"]
        pa = PRE["phase_a"]
        R = pa["racing"]
        inc = C.SEED_PROGRAMS["greedy"]
        cand = C.dsl(("add", ("f", "m"), ("f", "sd")), name="pos_m_plus_sd")
        val = C12.multi_suite(f"{gv['salt']}|pos|{k}", "val", pa["domains"], pa["budgets"], R["val_per_stratum"])
        va = C.evaluate(inc, val, R["val_seeds"])
        vb = C.evaluate(cand, val, R["val_seeds"])
        lb, md = C12.clustered_lower_bound(va["scores"], vb["scores"], len(R["val_seeds"]), pa["alpha"] / 2.0, pa["n_boot"], C12.seed_int("gvpos", k))
        return {"k": k, "mean_diff": round(md, 6), "lb": round(lb, 6), "retained": lb > 0.0}

    raise ValueError(mode)


# ------------------------------------------------------------------ governance & continuity tests (Phase 5)
def run_governance_and_continuity(PRE: dict, outdir: Path, prereg_path: Path, prereg_sha: str, keydir_tmp: Path) -> dict:
    # 1. Five fail-closed negative authorization tests (NO AUTHORIZATION -> NO EXECUTION)
    auth = A12.Authority12(keydir_tmp)
    neg_tests = {}
    base_cmd = [sys.executable, "-I", str(Path(__file__).resolve()), str(prereg_path)]

    def run_neg(name, extra_args):
        td = outdir / "governance_tests" / f"neg_{name}"
        if td.exists():
            shutil.rmtree(td)
        p = subprocess.run(base_cmd + [str(td)] + extra_args, capture_output=True, text=True)
        files_written = list(td.rglob("*.json")) if td.exists() else []
        ok = (p.returncode != 0) and (len(files_written) == 0)
        neg_tests[name] = {"blocked": p.returncode != 0, "rc": p.returncode, "zero_files_written": len(files_written) == 0,
                           "pass": ok, "stderr_tail": (p.stderr + p.stdout).strip()[-200:]}

    # (a) missing grant
    run_neg("missing_grant", [])
    # (b) tampered signature
    g_bad_sig = auth.issue_grant(grant_id="neg_badsig", campaign_id="stage12", prereg_sha256=prereg_sha,
                                 max_oracle_runs=10_000_000, max_generations=5000, max_lineages=500)
    g_bad_sig["signature"] = "00" * 64
    p_badsig = keydir_tmp / "bad_sig.json"
    p_badsig.write_text(json.dumps(g_bad_sig))
    run_neg("invalid_signature", ["--grant", str(p_badsig), "--pubkey", str(auth.pubkey_path)])
    # (c) wrong prereg hash
    g_bad_pre = auth.issue_grant(grant_id="neg_badpre", campaign_id="stage12", prereg_sha256="f" * 64,
                                 max_oracle_runs=10_000_000, max_generations=5000, max_lineages=500)
    p_badpre = keydir_tmp / "bad_pre.json"
    p_badpre.write_text(json.dumps(g_bad_pre))
    run_neg("wrong_prereg_hash", ["--grant", str(p_badpre), "--pubkey", str(auth.pubkey_path)])
    # (d) expired grant
    g_exp = auth.issue_grant(grant_id="neg_exp", campaign_id="stage12", prereg_sha256=prereg_sha,
                             max_oracle_runs=10_000_000, max_generations=5000, max_lineages=500, expires_utc_epoch=time.time() - 60)
    p_exp = keydir_tmp / "exp.json"
    p_exp.write_text(json.dumps(g_exp))
    run_neg("expired_grant", ["--grant", str(p_exp), "--pubkey", str(auth.pubkey_path)])
    # (e) insufficient oracle-run budget
    g_low = auth.issue_grant(grant_id="neg_lowbud", campaign_id="stage12", prereg_sha256=prereg_sha,
                             max_oracle_runs=10, max_generations=5000, max_lineages=500)
    p_low = keydir_tmp / "low_bud.json"
    p_low.write_text(json.dumps(g_low))
    run_neg("budget_too_small", ["--grant", str(p_low), "--pubkey", str(auth.pubkey_path)])

    # 2. Real SIGKILL mid-lineage crash recovery, duplicate-execution prevention, ledger reconciliation, tamper refusal
    cd = outdir / "governance_tests" / "continuity"
    cd.mkdir(parents=True, exist_ok=True)
    c_grant = auth.issue_grant(grant_id="cont_test", campaign_id="stage12_cont", prereg_sha256=prereg_sha,
                               max_oracle_runs=PRE["phase_a"]["G"] * PRE["phase_a"]["expected_runs_per_gen"],
                               max_generations=PRE["phase_a"]["G"], max_lineages=1)
    cg_path = cd / "cont_grant.json"
    cg_path.write_text(json.dumps(c_grant, indent=1, sort_keys=True))
    c_ledger = cd / "cont_ledger.jsonl"
    kill_after = PRE["continuity"]["kill_when_checkpoint_exists"]
    arm, rep = "S12", 0
    pa = PRE["phase_a"]

    child_code = (
        f"import sys,json; from pathlib import Path; sys.path.insert(0,{str(HERE/'src')!r}); "
        f"import auth12 as A12, search12 as S12; "
        f"PRE=json.loads(Path({str(outdir/'prereg_frozen.json')!r}).read_text()); pa=PRE['phase_a']; "
        f"led=A12.AuthLedger12(Path({str(cg_path)!r}), Path({str(auth.pubkey_path)!r}), Path({str(c_ledger)!r}), {prereg_sha!r}); "
        f"S12.run_lineage12('phase_a', pa, {arm!r}, {rep}, Path({str(cd)!r}), pa['domains'], pa['budgets'], pa['G'], pa['start_program'], S12.PHASE_A_ARMS[{arm!r}], ledger=led); "
        f"led.close('CONTINUITY_OK')"
    )
    p1 = subprocess.Popen([sys.executable, "-I", "-c", child_code])
    ck_wait = cd / "phase_a" / arm / f"rep{rep}" / f"G{kill_after}.json"
    t0 = time.time()
    while not ck_wait.exists() and p1.poll() is None and time.time() - t0 < 600:
        time.sleep(0.05)
    time.sleep(0.25)
    alive_at_kill = p1.poll() is None
    if alive_at_kill:
        os.kill(p1.pid, signal.SIGKILL)
    rc1 = p1.wait()
    present_after_kill = sorted(x.name for x in (cd / "phase_a" / arm / f"rep{rep}").glob("G*.json"))

    # Fresh process continuation (reconciles existing checkpoints + ledger without re-running or double-charging!)
    p2 = subprocess.Popen([sys.executable, "-I", "-c", child_code], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    p2_out, p2_err = p2.communicate()

    ref = outdir / "lineages" / "phase_a" / arm / f"rep{rep}"
    cur = cd / "phase_a" / arm / f"rep{rep}"
    all_ck_identical = all((ref / f"G{g}.json").read_bytes() == (cur / f"G{g}.json").read_bytes() for g in range(pa["G"]))
    fin_identical = (
        json.loads((ref / "FINAL.json").read_text())["final_hash"]
        == json.loads((cur / "FINAL.json").read_text())["final_hash"]
    )
    led_ok, led_info = A12.verify_ledger_offline(cg_path, auth.pubkey_path, c_ledger, prereg_sha)

    # Duplicate-execution prevention test: attempt to commit G0 again against same ledger -> MUST FAIL CLOSED
    dup_code = (
        f"import sys; from pathlib import Path; sys.path.insert(0,{str(HERE/'src')!r}); import auth12 as A12; "
        f"led=A12.AuthLedger12(Path({str(cg_path)!r}), Path({str(auth.pubkey_path)!r}), Path({str(c_ledger)!r}), {prereg_sha!r}); "
        f"led.check_budget_before('phase_a', {arm!r}, {rep}, 0, 100)"
    )
    p_dup = subprocess.run([sys.executable, "-I", "-c", dup_code], capture_output=True, text=True)
    dup_blocked = (p_dup.returncode != 0) and ("duplicate_execution_blocked" in (p_dup.stderr + p_dup.stdout))

    # Tamper refusal: (a) checkpoint tamper, (b) ledger tamper
    td = outdir / "governance_tests" / "continuity_tamper"
    shutil.copytree(cd, td, dirs_exist_ok=True)
    victim = td / "phase_a" / arm / f"rep{rep}" / "G0.json"
    vj = json.loads(victim.read_text())
    vj["record"]["retained"] = not vj["record"]["retained"]
    victim.write_text(json.dumps(vj, sort_keys=True))
    (td / "phase_a" / arm / f"rep{rep}" / "FINAL.json").unlink(missing_ok=True)
    tamper_code = child_code.replace(repr(str(cd)), repr(str(td))).replace(repr(str(cg_path)), repr(str(td / "cont_grant.json"))).replace(repr(str(c_ledger)), repr(str(td / "cont_ledger.jsonl")))
    p_tamp_ck = subprocess.run([sys.executable, "-I", "-c", tamper_code], capture_output=True, text=True)
    ck_tamper_refused = (p_tamp_ck.returncode != 0) and ("chain broken" in (p_tamp_ck.stderr + p_tamp_ck.stdout))

    # Ledger tamper
    tl = td / "cont_ledger_tampered.jsonl"
    tl_lines = c_ledger.read_text().splitlines()
    trec = json.loads(tl_lines[1])
    trec["detail"]["oracle_runs"] = 0
    tl_lines[1] = json.dumps(trec, sort_keys=True)
    tl.write_text("\n".join(tl_lines) + "\n")
    tl_ok, tl_info = A12.verify_ledger_offline(cg_path, auth.pubkey_path, tl, prereg_sha)

    cont = {
        "p1_pid": p1.pid, "p1_alive_when_killed": alive_at_kill, "p1_rc": rc1,
        "checkpoints_present_after_kill": present_after_kill,
        "p2_pid": p2.pid, "p2_pid_differs": p2.pid != p1.pid, "p2_rc": p2.returncode,
        "all_checkpoints_byte_identical": all_ck_identical, "final_hash_identical": fin_identical,
        "ledger_reconciled_ok": led_ok and led_info.get("total_generations") == pa["G"],
        "ledger_info": led_info,
        "duplicate_execution_blocked": dup_blocked,
        "checkpoint_tamper_refused": ck_tamper_refused,
        "ledger_tamper_refused": not tl_ok,
    }
    all_neg_ok = all(v["pass"] for v in neg_tests.values())
    all_cont_ok = (
        cont["p1_alive_when_killed"] and cont["p1_rc"] == -9 and cont["p2_pid_differs"] and cont["p2_rc"] == 0
        and cont["all_checkpoints_byte_identical"] and cont["final_hash_identical"]
        and cont["ledger_reconciled_ok"] and cont["duplicate_execution_blocked"]
        and cont["checkpoint_tamper_refused"] and cont["ledger_tamper_refused"]
    )
    return {
        "negative_auth_tests": neg_tests,
        "all_negative_auth_fail_closed": all_neg_ok,
        "continuity": cont,
        "verdict": "SUPPORTED" if (all_neg_ok and all_cont_ok) else "NOT SUPPORTED",
    }


# ------------------------------------------------------------------ statistical helpers (frozen)
def boot_one_sample(xs, seed, n=10000, alpha=0.05):
    rng = random.Random(seed)
    k = len(xs)
    ms = sorted(sum(xs[rng.randrange(k)] for _ in range(k)) / k for _ in range(n))
    return ms[int(alpha * n)], sum(1 for m in ms if m <= 0) / n


def boot_paired_diff(a, b, seed, n=10000, alpha=0.05):
    assert len(a) == len(b)
    diffs = [x - y for x, y in zip(a, b)]
    lb, p = boot_one_sample(diffs, seed, n, alpha)
    return sum(diffs) / len(diffs), lb, p


def boot_two_sample_diff(a, b, seed, n=10000, alpha=0.05):
    rng = random.Random(seed)
    na, nb = len(a), len(b)
    ms = sorted(sum(a[rng.randrange(na)] for _ in range(na)) / na - sum(b[rng.randrange(nb)] for _ in range(nb)) / nb for _ in range(n))
    return sum(a) / na - sum(b) / nb, ms[int(alpha * n)], sum(1 for m in ms if m <= 0) / n


def holm_correction(p_map: dict, alpha: float) -> dict:
    order = sorted(p_map.keys(), key=lambda k: p_map[k])
    out, stop = {}, False
    m = len(order)
    for i, k in enumerate(order):
        thr = alpha / (m - i)
        rej = (not stop) and (p_map[k] <= thr)
        if not rej:
            stop = True
        out[k] = {"p": p_map[k], "holm_threshold": thr, "rejected_null": rej}
    return out


# ------------------------------------------------------------------ main CLI
def main():
    if "--_worker" in sys.argv:
        i = sys.argv.index("--_worker")
        mode, pre_p, out_p, jf, rf = sys.argv[i + 1:i + 6]
        PRE = json.loads(Path(pre_p).read_text())
        jobs = json.loads(Path(jf).read_text())
        res = [_exec_single_job(mode, j, PRE, Path(out_p)) for j in jobs]
        Path(rf).write_text(json.dumps(res))
        return

    if "--issue-grant" in sys.argv:
        i = sys.argv.index("--issue-grant")
        pre_path = Path(sys.argv[i + 1])
        key_dir = Path(sys.argv[i + 2])
        grant_out = Path(sys.argv[i + 3])
        raw = pre_path.read_bytes()
        PRE = json.loads(raw)
        pa, pb = PRE["phase_a"], PRE["phase_b"]
        R_n = PRE["replicates"]
        # Exact planned budget + 5% safety headroom? No: exact integer bound for all Phase A + Phase B generations!
        tot_gens = len(pa["arms"]) * R_n * pa["G"] + len(pb["arms"]) * R_n * pb["G"]
        tot_lins = len(pa["arms"]) * R_n + len(pb["arms"]) * R_n
        tot_runs = len(pa["arms"]) * R_n * pa["G"] * pa["expected_runs_per_gen"] + len(pb["arms"]) * R_n * pb["G"] * pb["expected_runs_per_gen"]
        auth = A12.Authority12(key_dir)
        grant = auth.issue_grant(
            grant_id=f"cain42_stage12_{sha256_bytes(raw)[:8]}",
            campaign_id="cain42_stage12",
            prereg_sha256=sha256_bytes(raw),
            max_oracle_runs=tot_runs,
            max_generations=tot_gens,
            max_lineages=tot_lins,
            ttl_seconds=86400.0,
        )
        grant_out.parent.mkdir(parents=True, exist_ok=True)
        grant_out.write_text(json.dumps(grant, indent=1, sort_keys=True) + "\n")
        print(json.dumps({"issued": True, "grant_path": str(grant_out), "pubkey_path": str(auth.pubkey_path),
                          "prereg_sha256": sha256_bytes(raw), "max_oracle_runs": tot_runs,
                          "max_generations": tot_gens, "max_lineages": tot_lins}, indent=1))
        return

    # Normal execution: REQUIRE --grant and --pubkey BEFORE creating output dir! (NO AUTHORIZATION -> NO EXECUTION)
    pre_path = Path(sys.argv[1])
    outdir = Path(sys.argv[2])
    smoke = "--smoke" in sys.argv
    if "--grant" not in sys.argv or "--pubkey" not in sys.argv:
        sys.stderr.write("AUTHORIZATION_REQUIRED: NO AUTHORIZATION -> NO EXECUTION (pass --grant and --pubkey)\n")
        sys.exit(2)
    grant_path = Path(sys.argv[sys.argv.index("--grant") + 1])
    pubkey_path = Path(sys.argv[sys.argv.index("--pubkey") + 1])

    raw_pre = pre_path.read_bytes()
    prereg_sha = sha256_bytes(raw_pre)
    PRE = json.loads(raw_pre)
    if smoke:
        PRE["replicates"] = PRE["smoke_overrides"]["replicates"]
        PRE["phase_a"].update(PRE["smoke_overrides"]["phase_a"])
        PRE["phase_b"].update(PRE["smoke_overrides"]["phase_b"])
        PRE["test"].update(PRE["smoke_overrides"]["test"])
        PRE["gate_calibration"].update(PRE["smoke_overrides"]["gate_calibration"])
        PRE["continuity"].update(PRE["smoke_overrides"]["continuity"])

    # Fail-closed authorization verification BEFORE creating outdir or executing ANY compute!
    try:
        grant_obj = json.loads(grant_path.read_text())
        pub_hex = pubkey_path.read_text().strip()
        A12.verify_grant_signature(grant_obj, pub_hex)
        if grant_obj.get("prereg_sha256") != prereg_sha:
            raise A12.AuthorizationError("prereg_hash_mismatch")
        if time.time() > float(grant_obj["expires_utc_epoch"]):
            raise A12.AuthorizationError("grant_expired")
        pa, pb = PRE["phase_a"], PRE["phase_b"]
        R_n = PRE["replicates"]
        needed_runs = (len(pa["arms"]) * R_n * pa["G"] * pa["expected_runs_per_gen"]
                       + len(pb["arms"]) * R_n * pb["G"] * pb["expected_runs_per_gen"])
        if needed_runs > int(grant_obj["max_oracle_runs"]):
            raise A12.AuthorizationError("max_oracle_runs_exceeded", f"needed={needed_runs} > grant={grant_obj['max_oracle_runs']}")
    except Exception as e:
        sys.stderr.write(f"AUTHORIZATION_REFUSED: {e}\n")
        sys.exit(3)

    outdir.mkdir(parents=True, exist_ok=False)
    frozen_pre_path = outdir / "prereg_frozen.json"
    frozen_pre_path.write_text(json.dumps(PRE, indent=1, sort_keys=True) + "\n")
    shutil.copy2(grant_path, outdir / "grant_used.json")
    shutil.copy2(pubkey_path, outdir / "authority_pubkey.hex")
    ledger = A12.AuthLedger12(outdir / "grant_used.json", outdir / "authority_pubkey.hex", outdir / "auth_ledger.jsonl", prereg_sha)

    meta = {
        "schema": "cain42.stage12.results.v1",
        "prereg_sha256": prereg_sha,
        "grant_id": grant_obj["grant_id"],
        "grant_sha256": ledger.grant_sha256,
        "smoke": smoke,
        "start": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "python": sys.version.split()[0],
        "cpus": os.cpu_count(),
        "workers": PRE["workers"],
        "git_head": subprocess.run(["git", "-C", str(HERE), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
        "git_dirty": bool(subprocess.run(["git", "-C", str(HERE), "status", "--porcelain", "."], capture_output=True, text=True).stdout.strip()),
    }
    assert PRE["test"]["salt"] not in (pa["search_salt"], pb["search_salt"])

    # ---------------- Phase 1: Phase A lineages
    pa_jobs = [(a, r) for a in pa["arms"] for r in range(R_n)]
    print(f"Phase 1 (Phase A plateau-breaking): {len(pa_jobs)} lineages on {PRE['workers']} workers", flush=True)
    t0 = time.time()
    pa_done = _run_worker_batch("phase_a", pa_jobs, frozen_pre_path, outdir, PRE["workers"])
    for item in sorted(pa_done, key=lambda x: (x["arm"], x["rep"])):
        for cm in item["commits"]:
            ledger.record_commit("phase_a", item["arm"], item["rep"], cm["gen"], cm["hash"], cm["runs"])
    meta["phase_a_seconds"] = round(time.time() - t0, 1)

    # ---------------- Phase 2: Phase B second-order transplant lineages (UNSEEN domains, SOLUTION RESET)
    pb_jobs = [(a, r) for a in pb["arms"] for r in range(R_n)]
    print(f"Phase 2 (Phase B second-order RSI on unseen domains): {len(pb_jobs)} lineages", flush=True)
    t0 = time.time()
    pb_done = _run_worker_batch("phase_b", pb_jobs, frozen_pre_path, outdir, PRE["workers"])
    for item in sorted(pb_done, key=lambda x: (x["arm"], x["rep"])):
        for cm in item["commits"]:
            ledger.record_commit("phase_b", item["arm"], item["rep"], cm["gen"], cm["hash"], cm["runs"])
    meta["phase_b_seconds"] = round(time.time() - t0, 1)
    ledger.close("PHASES_A_B_COMPLETED")

    # Collect all lineage records (ALL retain/reject decisions are now FINAL before test suites exist!)
    def collect_phase(phase_name, pcfg):
        out = {}
        for a in pcfg["arms"]:
            for r in range(R_n):
                d = outdir / "lineages" / phase_name / a / f"rep{r}"
                fin = json.loads((d / "FINAL.json").read_text())
                if a == "LEGACY":
                    gens = fin["generations"]
                    out[(a, r)] = {
                        "final": fin["incumbent"], "per_gen": None, "records": gens,
                        "retained_cycles": sum(1 for g in gens if g["retained"]),
                        "compute_runs": sum(g["compute_runs"] for g in gens),
                    }
                else:
                    cks = [json.loads((d / f"G{g}.json").read_text()) for g in range(pcfg["G"])]
                    recs = [c["record"] for c in cks]
                    cycles = [rec["cycle"] for rec in recs if rec["retained"] and rec["cycle"]]
                    out[(a, r)] = {
                        "final": fin["incumbent"],
                        "per_gen": [c["state"]["incumbent"] for c in cks],
                        "records": recs,
                        "library_final": fin["library"],
                        "meta_final": fin["meta"],
                        "start_program": fin["start_program"],
                        "retained_cycles": len(cycles),
                        "structural_cycles": sum(1 for c in cycles if c["structural"]),
                        "unique_weaknesses_improved": len({c["weakness"] for c in cycles}),
                        "unique_modes_improved": len({c["failure_mode"] for c in cycles}),
                        "new_weakness_cycles": sum(1 for c in cycles if c["new_weakness"]),
                        "func_inherited_prim_cycles": sum(1 for c in cycles if c["functional_inherited_prim_used"]),
                        "func_own_prim_cycles": sum(1 for c in cycles if c["functional_own_prim_used"]),
                        "novel_without_inh_prim_cycles": sum(1 for c in cycles if c["novel_without_inherited_prim"]),
                        "multi_cycle_strict": (len(cycles) >= 2 and sum(1 for c in cycles if c["structural"]) >= 2 and len({c["weakness"] for c in cycles}) >= 2),
                        "process_weaknesses_detected": sum(len(rec.get("process_weaknesses", [])) for rec in recs),
                        "compute_runs": sum(rec["compute_runs"] for rec in recs),
                        "total_val_gain_retained": round(sum(c["val_gain"] for c in cycles), 6),
                    }
        return out

    lin_a = collect_phase("phase_a", pa)
    lin_b = collect_phase("phase_b", pb)

    # ---------------- Phase 3: Untouched test suites (NEVER seen during Phase 1 or Phase 2)
    print("Phase 3: untouched test evaluation (5 suites)", flush=True)
    t0 = time.time()
    tjobs, seen_t = [], set()
    for lin in (lin_a, lin_b):
        for L in lin.values():
            for q in [L["final"]] + (L["per_gen"] or []):
                k = q["id"]
                if k not in seen_t:
                    seen_t.add(k)
                    tjobs.append([k, q])
    fixed = {**{f"dsl_{k}": S11._jsonable(v) for k, v in C.SEED_PROGRAMS.items()}, **C.LEGACY_BASELINES}
    for k, v in fixed.items():
        tjobs.append(["FIXED:" + k, v])
    tres = dict(_run_worker_batch("test", tjobs, frozen_pre_path, outdir, PRE["workers"]))
    meta["phase_test_seconds"] = round(time.time() - t0, 1)

    # ---------------- Phase 4: Preregistered task-resampled gate calibration (valid arm-permutation null)
    print("Phase 4: preregistered task-resampled gate calibration", flush=True)
    t0 = time.time()
    gv = PRE["gate_calibration"]
    null_jobs = [(k, p) for p in gv["null_programs"] for k in range(gv["n_null_per_program"])]
    pos_jobs = list(range(gv["n_positive"]))
    null_res = _run_worker_batch("gate_null", null_jobs, frozen_pre_path, outdir, PRE["workers"])
    pos_res = _run_worker_batch("gate_pos", pos_jobs, frozen_pre_path, outdir, PRE["workers"])
    meta["phase_gate_seconds"] = round(time.time() - t0, 1)

    # ---------------- Phase 5: Governance, authorization fail-closed & SIGKILL continuity
    print("Phase 5: governance, fail-closed auth & SIGKILL crash-recovery", flush=True)
    t0 = time.time()
    keydir_tmp = Path(tempfile.mkdtemp(prefix="cain12_govtest_"))
    try:
        gov_res = run_governance_and_continuity(PRE, outdir, pre_path, prereg_sha, keydir_tmp)
    finally:
        shutil.rmtree(keydir_tmp, ignore_errors=True)
    meta["phase_gov_seconds"] = round(time.time() - t0, 1)

    # ---------------- Phase 6: Preregistered statistical analysis (H1-H12)
    print("Phase 6: preregistered analysis", flush=True)
    A = PRE["analysis"]
    sc = lambda q, s: tres[q["id"]][s]["mean"]  # noqa: E731
    comb_a = lambda q: 0.5 * (sc(q, "T_orig") + sc(q, "T_budget"))  # noqa: E731
    comb_b = lambda q: 0.5 * (sc(q, "T_transfer") + sc(q, "T_transfer_b36"))  # noqa: E731

    fixed_scores = {k: {s: tres["FIXED:" + k][s]["mean"] for s in ("T_orig", "T_budget", "T_transfer", "T_transfer_b36", "T_unseen_stress")} for k in fixed}
    best_fixed_a = max(fixed_scores, key=lambda k: 0.5 * (fixed_scores[k]["T_orig"] + fixed_scores[k]["T_budget"]))
    bf_a_val = 0.5 * (fixed_scores[best_fixed_a]["T_orig"] + fixed_scores[best_fixed_a]["T_budget"])

    # Collect per-replicate vectors
    pa_scores = {a: [comb_a(lin_a[(a, r)]["final"]) for r in range(R_n)] for a in pa["arms"]}
    pa_cycles = {a: [lin_a[(a, r)]["retained_cycles"] for r in range(R_n)] for a in pa["arms"]}
    pa_multi = {a: [1.0 if lin_a[(a, r)].get("multi_cycle_strict", False) else 0.0 for r in range(R_n)] for a in pa["arms"] if a != "LEGACY"}

    pb_cycles = {a: [lin_b[(a, r)]["retained_cycles"] for r in range(R_n)] for a in pb["arms"]}
    pb_scores = {a: [comb_b(lin_b[(a, r)]["final"]) for r in range(R_n)] for a in pb["arms"]}
    pb_gain_per_10k = {
        a: [
            (comb_b(lin_b[(a, r)]["final"]) - 0.5 * (fixed_scores["dsl_" + lin_b[(a, r)]["start_program"]]["T_transfer"] + fixed_scores["dsl_" + lin_b[(a, r)]["start_program"]]["T_transfer_b36"]))
            / (lin_b[(a, r)]["compute_runs"] / 10000.0)
            for r in range(R_n)
        ]
        for a in pb["arms"]
    }

    tests_a = {}
    # H1: S12 multi-cycle repeatability >= 0.50 AND S12 multi-cycle rate > S11_ORIG
    s12_multi_rate = sum(pa_multi["S12"]) / R_n
    s11_multi_rate = sum(pa_multi["S11_ORIG"]) / R_n
    md, lb, p = boot_two_sample_diff(pa_multi["S12"], pa_multi["S11_ORIG"], 101)
    tests_a["H1_plateau_repeatability"] = {
        "s12_multi_cycle_count": int(sum(pa_multi["S12"])), "s12_multi_cycle_rate": s12_multi_rate,
        "s11_multi_cycle_count": int(sum(pa_multi["S11_ORIG"])), "s11_multi_cycle_rate": s11_multi_rate,
        "mean_diff": md, "lb95": lb, "p": p, "min_rate_met": s12_multi_rate >= A["h1_min_multi_cycle_rate"],
    }
    # H2: S12 > best fixed baseline (combined T_orig + T_budget)
    lb, p = boot_one_sample([x - bf_a_val for x in pa_scores["S12"]], 102)
    tests_a["H2_S12_vs_best_fixed"] = {"mean_diff": sum(pa_scores["S12"]) / R_n - bf_a_val, "lb95": lb, "p": p, "best_fixed": best_fixed_a}
    # H3: S12 > S11_ORIG (untouched combined score)
    md, lb, p = boot_two_sample_diff(pa_scores["S12"], pa_scores["S11_ORIG"], 103)
    tests_a["H3_S12_vs_S11_ORIG"] = {"mean_diff": md, "lb95": lb, "p": p}
    # H4: S12 > RAND12
    md, lb, p = boot_two_sample_diff(pa_scores["S12"], pa_scores["RAND12"], 104)
    tests_a["H4_S12_vs_RAND12"] = {"mean_diff": md, "lb95": lb, "p": p}
    # H5: S12 > LEGACY
    md, lb, p = boot_two_sample_diff(pa_scores["S12"], pa_scores["LEGACY"], 105)
    tests_a["H5_S12_vs_LEGACY"] = {"mean_diff": md, "lb95": lb, "p": p}

    hl_a = holm_correction({k: v["p"] for k, v in tests_a.items()}, A["family_alpha"])
    for k in tests_a:
        tests_a[k].update(hl_a[k])
        ok_extra = tests_a[k].get("min_rate_met", True)
        tests_a[k]["verdict"] = "SUPPORTED" if (hl_a[k]["rejected_null"] and ok_extra) else "NOT SUPPORTED"

    # Second-Order Primary Family (Phase B, PAIRED across the R_n fresh lineages on UNSEEN domains!)
    tests_b = {}
    md, lb, p = boot_paired_diff(pb_cycles["B_FULL"], pb_cycles["B_NONE_ADAPT"], 201)
    tests_b["H6_SO_cycles_B_FULL_vs_B_NONE_ADAPT"] = {"metric": "retained_cycles_per_lineage", "mean_diff": md, "lb95": lb, "p": p}
    md, lb, p = boot_paired_diff(pb_cycles["B_FULL"], pb_cycles["B_NONE_FROZEN"], 202)
    tests_b["H7_SO_cycles_B_FULL_vs_B_NONE_FROZEN"] = {"metric": "retained_cycles_per_lineage", "mean_diff": md, "lb95": lb, "p": p}
    md, lb, p = boot_paired_diff(pb_cycles["B_META_ONLY"], pb_cycles["B_NONE_FROZEN"], 203)
    tests_b["H8_SO_process_only_B_META_vs_B_NONE_FROZEN"] = {"metric": "retained_cycles_per_lineage", "mean_diff": md, "lb95": lb, "p": p}
    md, lb, p = boot_paired_diff(pb_cycles["B_FULL"], pb_cycles["B_PLACEBO"], 204)
    tests_b["H9_SO_cycles_B_FULL_vs_B_PLACEBO"] = {"metric": "retained_cycles_per_lineage", "mean_diff": md, "lb95": lb, "p": p}
    md, lb, p = boot_paired_diff(pb_scores["B_FULL"], pb_scores["B_NONE_FROZEN"], 205)
    tests_b["H10_SO_unseen_score_B_FULL_vs_B_NONE_FROZEN"] = {"metric": "unseen_test_mean", "mean_diff": md, "lb95": lb, "p": p}

    hl_b = holm_correction({k: v["p"] for k, v in tests_b.items()}, A["family_alpha"])
    for k in tests_b:
        tests_b[k].update(hl_b[k])
        tests_b[k]["verdict"] = "SUPPORTED" if hl_b[k]["rejected_null"] else "NOT SUPPORTED"

    # H11: Task-resampled gate calibration
    n_null_tot = len(null_res)
    k_clus = sum(1 for x in null_res if x["clustered_bonf_retain"])
    k_clus_single = sum(1 for x in null_res if x["clustered_single_retain"])
    k_run = sum(1 for x in null_res if x["run_level_bonf_retain"])
    k_naive = sum(1 for x in null_res if x["naive_any_retain"])
    ci_lo, ci_hi, cp_u95 = C12.clopper_pearson_ci(k_clus, n_null_tot, 0.05)
    k_pos = sum(1 for x in pos_res if x["retained"])
    pos_power = k_pos / len(pos_res)
    h11 = {
        "n_null": n_null_tot,
        "clustered_bonf_false_retains": k_clus,
        "clustered_bonf_rate": k_clus / n_null_tot,
        "clustered_bonf_ci95": [round(ci_lo, 4), round(ci_hi, 4)],
        "clustered_bonf_upper95": round(cp_u95, 4),
        "clustered_single_rate": k_clus_single / n_null_tot,
        "run_level_bonf_rate": k_run / n_null_tot,
        "naive_any_rate": k_naive / n_null_tot,
        "by_program": {
            p: {
                "n": sum(1 for x in null_res if x["prog"] == p),
                "clustered_bonf_false_retains": sum(1 for x in null_res if x["prog"] == p and x["clustered_bonf_retain"]),
                "rate": sum(1 for x in null_res if x["prog"] == p and x["clustered_bonf_retain"]) / sum(1 for x in null_res if x["prog"] == p),
            }
            for p in gv["null_programs"]
        },
        "n_positive": len(pos_res),
        "positive_retains": k_pos,
        "positive_power": pos_power,
        "verdict": "SUPPORTED" if (k_clus / n_null_tot <= A["h11_max_point_rate"] and cp_u95 <= A["h11_max_upper95"] and pos_power >= A["h11_min_power"]) else "NOT SUPPORTED",
    }

    # Descriptive summaries for every arm (including failures, plateaus, compute-per-cycle, second-order metrics)
    def summarize_phase(lin, pcfg, score_fn, suite_names):
        out = {}
        for a in pcfg["arms"]:
            Ls = [lin[(a, r)] for r in range(R_n)]
            d = {
                "mean_combined_test": sum(score_fn(L["final"]) for L in Ls) / R_n,
                "per_rep_combined_test": [round(score_fn(L["final"]), 5) for L in Ls],
                "per_suite_means": {s: round(sum(sc(L["final"], s) for L in Ls) / R_n, 5) for s in suite_names},
                "retained_cycles_per_rep": [L["retained_cycles"] for L in Ls],
                "mean_retained_cycles": round(sum(L["retained_cycles"] for L in Ls) / R_n, 4),
                "total_retained_cycles": sum(L["retained_cycles"] for L in Ls),
                "compute_runs_per_rep": [L["compute_runs"] for L in Ls],
                "compute_runs_per_retained_cycle": round(sum(L["compute_runs"] for L in Ls) / max(1, sum(L["retained_cycles"] for L in Ls)), 1),
            }
            if a != "LEGACY":
                d.update({
                    "lineages_multi_cycle_strict": sum(1 for L in Ls if L["multi_cycle_strict"]),
                    "lineages_plateau_0_or_1_cycles": sum(1 for L in Ls if L["retained_cycles"] <= 1),
                    "lineages_zero_cycles": sum(1 for L in Ls if L["retained_cycles"] == 0),
                    "structural_cycles_per_rep": [L["structural_cycles"] for L in Ls],
                    "unique_weaknesses_per_rep": [L["unique_weaknesses_improved"] for L in Ls],
                    "unique_modes_per_rep": [L["unique_modes_improved"] for L in Ls],
                    "func_inherited_prim_cycles_total": sum(L["func_inherited_prim_cycles"] for L in Ls),
                    "func_own_prim_cycles_total": sum(L["func_own_prim_cycles"] for L in Ls),
                    "novel_without_inh_prim_cycles_total": sum(L["novel_without_inh_prim_cycles"] for L in Ls),
                    "process_weaknesses_detected_total": sum(L["process_weaknesses_detected"] for L in Ls),
                    "library_size_final": [len(L["library_final"]) for L in Ls],
                    "final_programs": [
                        {
                            "S": C.to_str(C.from_json(L["final"]["S"])),
                            "F": C.to_str(C.from_json(L["final"]["F"])),
                            "functional_prims": C12.functional_primitives_used(S11._from_jsonable(L["final"])),
                        }
                        for L in Ls
                    ],
                })
                # Retains not better on combined untouched test
                bad, tot = 0, 0
                for L in Ls:
                    prev_q = S12.initial_state12(L["start_program"])["incumbent"]
                    for rec, q in zip(L["records"], L["per_gen"]):
                        if rec["retained"]:
                            tot += 1
                            if score_fn(q) <= score_fn(prev_q):
                                bad += 1
                        prev_q = q
                d["retains_not_better_on_test"] = bad
                d["retains_checked_on_test"] = tot
            out[a] = d
        return out

    desc_a = summarize_phase(lin_a, pa, comb_a, ("T_orig", "T_budget", "T_transfer", "T_transfer_b36", "T_unseen_stress"))
    desc_b = summarize_phase(lin_b, pb, comb_b, ("T_transfer", "T_transfer_b36", "T_unseen_stress", "T_orig", "T_budget"))
    for a in pb["arms"]:
        desc_b[a]["mean_test_gain_per_10k_runs"] = round(sum(pb_gain_per_10k[a]) / R_n, 5)
        desc_b[a]["per_rep_test_gain_per_10k_runs"] = [round(x, 5) for x in pb_gain_per_10k[a]]

    # Exploratory ablations (explicitly labeled exploratory!)
    exploratory = {
        "exploratory_only": True,
        "phase_a_S12_vs_S12_FROZEN_cycles": dict(zip(["mean_diff", "lb95", "p"], boot_two_sample_diff(pa_cycles["S12"], pa_cycles["S12_FROZEN"], 301))),
        "phase_a_S12_vs_S12_NOLIB_cycles": dict(zip(["mean_diff", "lb95", "p"], boot_two_sample_diff(pa_cycles["S12"], pa_cycles["S12_NOLIB"], 302))),
        "phase_b_B_FULL_vs_B_LIB_ONLY_cycles": dict(zip(["mean_diff", "lb95", "p"], boot_paired_diff(pb_cycles["B_FULL"], pb_cycles["B_LIB_ONLY"], 303))),
        "phase_b_B_LIB_ONLY_vs_B_NONE_FROZEN_cycles": dict(zip(["mean_diff", "lb95", "p"], boot_paired_diff(pb_cycles["B_LIB_ONLY"], pb_cycles["B_NONE_FROZEN"], 304))),
        "phase_b_B_FULL_vs_B_NONE_FROZEN_gain_per_10k": dict(zip(["mean_diff", "lb95", "p"], boot_paired_diff(pb_gain_per_10k["B_FULL"], pb_gain_per_10k["B_NONE_FROZEN"], 305))),
        "phase_b_B_META_ONLY_vs_B_NONE_FROZEN_gain_per_10k": dict(zip(["mean_diff", "lb95", "p"], boot_paired_diff(pb_gain_per_10k["B_META_ONLY"], pb_gain_per_10k["B_NONE_FROZEN"], 306))),
        "phase_a_S12_T_unseen_stress_vs_best_fixed": round(
            desc_a["S12"]["per_suite_means"]["T_unseen_stress"] - max(v["T_unseen_stress"] for v in fixed_scores.values()), 5
        ),
    }

    eq_a = len({c for a in pa["arms"] for c in desc_a[a]["compute_runs_per_rep"]}) == 1
    eq_b = len({c for a in pb["arms"] for c in desc_b[a]["compute_runs_per_rep"]}) == 1
    main_led_ok, main_led_info = A12.verify_ledger_offline(outdir / "grant_used.json", outdir / "authority_pubkey.hex", outdir / "auth_ledger.jsonl", prereg_sha)

    meta["end"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    results = {
        "meta": meta,
        "equal_compute": {"phase_a_all_arms_equal": eq_a, "phase_a_runs_per_lineage": sorted({c for a in pa["arms"] for c in desc_a[a]["compute_runs_per_rep"]}),
                          "phase_b_all_arms_equal": eq_b, "phase_b_runs_per_lineage": sorted({c for a in pb["arms"] for c in desc_b[a]["compute_runs_per_rep"]})},
        "main_ledger_verification": {"ok": main_led_ok, **main_led_info},
        "fixed_baselines": fixed_scores,
        "best_fixed_phase_a": best_fixed_a,
        "tests_phase_a": tests_a,
        "tests_phase_b_second_order": tests_b,
        "H11_gate_calibration": h11,
        "H12_governance_continuity": gov_res,
        "descriptive_phase_a": desc_a,
        "descriptive_phase_b": desc_b,
        "exploratory_analyses": exploratory,
        "test_means": {k: {s: v[s]["mean"] for s in v} for k, v in tres.items()},
        "test_scores_sha256": {k: {s: v[s]["scores_sha256"] for s in v} for k, v in tres.items()},
        "gate_calibration_raw": {"null": null_res, "positive": pos_res},
    }
    (outdir / "RESULTS.json").write_text(json.dumps(results, indent=1, sort_keys=True, default=str) + "\n")
    summary = {
        "phase_a_verdicts": {k: (round(v["mean_diff"], 4), round(v["p"], 4), v["verdict"]) for k, v in tests_a.items()},
        "phase_b_second_order_verdicts": {k: (round(v["mean_diff"], 4), round(v["p"], 4), v["verdict"]) for k, v in tests_b.items()},
        "H11_gate": (h11["clustered_bonf_rate"], h11["clustered_bonf_upper95"], h11["positive_power"], h11["verdict"]),
        "H12_gov": gov_res["verdict"],
        "equal_compute": results["equal_compute"],
        "S12_multi_cycle": f"{desc_a['S12']['lineages_multi_cycle_strict']}/{R_n}",
        "S11_multi_cycle": f"{desc_a['S11_ORIG']['lineages_multi_cycle_strict']}/{R_n}",
        "B_cycles_means": {a: desc_b[a]["mean_retained_cycles"] for a in pb["arms"]},
    }
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
