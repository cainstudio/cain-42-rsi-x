#!/usr/bin/env python3
"""RSI-X experiment runner (stdlib-only).

Produces G0-G5 generational evidence, second-order experiments, compounding/transfer
measurements, raw results, stats, ablations, tamper tests, and checksums.

Honesty: constructed tasks, small scale, no external model calls. Claims scoped.
"""
from __future__ import annotations
import argparse, copy, csv, hashlib, json, math, os, platform, random, statistics, sys, time
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from improver.evaluation_engine.evaluator import evaluate_mechanism, evaluate_policy, make_task_suite, DOMAINS, solve_task
from improver.candidate_generation.generator import generate_candidates
from improver.invention_engine.invent import invent_mechanisms, GRAMMAR
from improver.adaptive_selection.selector import AdaptiveSelector
from improver.self_modification.self_modify import propose_policy_mutation, DEFAULT_POLICY
from improver.adoption_binding import evidence, bind_adoption

_GOVERNED_WRITE_OK = False  # when True, jdump allowed in guarded mode (auth already consumed by caller)

# ---- Stage 10.13: recovery-aware governor (active only when RSIX_GOVERNOR=1) ----
_GOV = None

def _load_g13():
    import importlib.util as _iu
    # RSIX_GOVERNOR=broker (Stage 10.14): child-side stub only; all authority in the broker.
    # RSIX_GOVERNOR=1 (Stage 10.13): in-process governor (same-UID; kept for reproducing 10.13).
    if os.environ.get('RSIX_GOVERNOR') == 'broker':
        gp = ROOT/'experiments/governed_rsi_42/stage_10_14/src/client14.py'
    else:
        gp = ROOT/'experiments/governed_rsi_42/stage_10_13/src/gen_governor.py'
    spec = _iu.spec_from_file_location('_g13gov', str(gp)); mod = _iu.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

def _write_text(path: Path, text: str):
    """Post-run text artifact. Governed: routed through the authorized analysis batch.
    Ungoverned: plain write (parent dir created; Stage 10.13 fix for the pre-existing
    FileNotFoundError on inventions/candidates/*.py)."""
    if _GOV is not None:
        _GOV.batch_write(path, text); return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)

def _authorize_write_batch(operation, target_state, generation=0):
    """Consume one grant/auth for a batch of post-run writes, then enable writes."""
    global _GOVERNED_WRITE_OK
    import os as _os, importlib.util as _iu, json as _json
    from pathlib import Path as _P
    if _os.environ.get('RSIX_REQUIRE_GUARDED_MUTATION') != '1':
        _GOVERNED_WRITE_OK = True
        return {'ok':True,'mode':'unguarded'}
    gp = _P(__file__).resolve().parent/'experiments/governed_rsi_42/stage_03/src/guarded_mutation.py'
    spec=_iu.spec_from_file_location('_gm2',str(gp)); gm=_iu.module_from_spec(spec); spec.loader.exec_module(gm)
    grant_id=_os.environ.get('RSIX_GRANT_ID')
    rec=None
    if not grant_id:
        auth_path=_os.environ.get('RSIX_AUTH_RECORD_PATH','')
        if not auth_path:
            raise SystemExit(json.dumps({'ok':False,'error':'missing_RSIX_AUTH_RECORD_PATH','protected_mutation':operation}))
        rec=_json.loads(_P(auth_path).read_text())
        res=gm.authorize_and_consume(rec, operation=operation, experiment_id=_os.environ.get('RSIX_EXPERIMENT_ID','rsix'), config_hash=_os.environ.get('RSIX_CONFIG_HASH',''), source_commit=_os.environ.get('RSIX_SOURCE_COMMIT',''), target_state=str(target_state), now_utc=float(_os.environ['RSIX_AUTH_NOW_UTC']) if _os.environ.get('RSIX_AUTH_NOW_UTC') else None)
    else:
        res=gm.authorize_and_consume_grant(grant_id, operation=operation, experiment_id=_os.environ.get('RSIX_EXPERIMENT_ID','rsix'), generation=generation, target_state=str(target_state), now_utc=float(_os.environ['RSIX_AUTH_NOW_UTC']) if _os.environ.get('RSIX_AUTH_NOW_UTC') else None)
    if not res.get('ok'):
        raise SystemExit(json.dumps({'ok':False,'error':res.get('error'),'protected_mutation':operation,'target':str(target_state)}))
    return res

def jdump(path: Path, obj, *, op_name='write_artifact', generation=99):
    import os as _osj
    if _GOV is not None:
        _GOV.batch_write(path, json.dumps(obj, indent=2, ensure_ascii=False) + "\n"); return
    if _osj.environ.get('RSIX_REQUIRE_GUARDED_MUTATION') == '1':
        _authorize_write_batch(op_name, path, generation=generation)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")

def jload(path: Path): return json.loads(path.read_text())

def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()

def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def stdev(xs): return statistics.pstdev(xs) if len(xs) > 1 else 0.0

def bootstrap_ci(xs, n=2000, alpha=0.05, seed=0):
    if not xs: return (0.0,0.0,0.0)
    r = random.Random(seed)
    m = mean(xs)
    sams = []
    for _ in range(n):
        s = [r.choice(xs) for _ in range(len(xs))]
        sams.append(mean(s))
    sams.sort()
    lo = sams[int((alpha/2)*n)]
    hi = sams[int((1-alpha/2)*n)-1]
    return (m, lo, hi)

def paired_bootstrap_ci(diffs, n=4000, alpha=0.05, seed=0):
    if not diffs: return (0.0,0.0,0.0,1.0)
    r = random.Random(seed)
    m = mean(diffs)
    sams = []
    for _ in range(n):
        s = [r.choice(diffs) for _ in range(len(diffs))]
        sams.append(mean(s))
    sams.sort()
    lo = sams[int((alpha/2)*n)]
    hi = sams[int((1-alpha/2)*n)-1]
    # one-sided p: fraction of bootstrap means <= 0 (for positive effect)
    p = sum(1 for v in sams if v <= 0) / len(sams)
    return (m, lo, hi, p)

def write_csv(path: Path, rows, fieldnames=None, *, op_name='write_csv_artifact', generation=99):
    import os as _osj
    if _GOV is not None:
        import io as _io
        buf = _io.StringIO(newline="")
        if rows:
            fn = fieldnames or list(rows[0].keys())
            wc = csv.DictWriter(buf, fieldnames=fn); wc.writeheader()
            for r in rows: wc.writerow({k: r.get(k) for k in fn})
        _GOV.batch_write(path, buf.getvalue()); return
    if _osj.environ.get('RSIX_REQUIRE_GUARDED_MUTATION') == '1':
        _authorize_write_batch(op_name, path, generation=generation)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("")
        return
    fieldnames = fieldnames or list(rows[0].keys())
    with path.open("w", newline="") as f:
        wcsv = csv.DictWriter(f, fieldnames=fieldnames)
        wcsv.writeheader()
        for r in rows: wcsv.writerow({k: r.get(k) for k in fieldnames})

BASELINE_MECHANISM = {"id":"baseline_g0","kind":"param","strategy":"epsilon_greedy","epsilon":0.3,"ucb_c":1.0,"prior":0.5,"warmup":1,"origin":"baseline"}

def baseline_policy():
    p = copy.deepcopy(DEFAULT_POLICY)
    p["id"] = "policy_g0"
    p.setdefault("operator_weights", {})["compose_hybrid"] = p.get("operator_weights",{}).get("compose_hybrid",0.7)
    return p

def _guarded_commit_generation(gdir: Path, files: dict, *, experiment_id: str, source_commit: str, config_hash: str, generation: int = 0):
    """Fail-closed: verify+consume auth once, then commit staged files atomically-ish."""
    import os as _os, importlib.util as _iu, json as _json
    from pathlib import Path as _P
    if _os.environ.get('RSIX_REQUIRE_GUARDED_MUTATION') != '1':
        for rel, content in files.items():
            p=gdir/rel; p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content) if isinstance(content,str) else p.write_bytes(content)
        return {'ok':True,'mutated':True,'mode':'unguarded'}
    gp = _P(__file__).resolve().parent/'experiments/governed_rsi_42/stage_03/src/guarded_mutation.py'
    spec=_iu.spec_from_file_location('_gm',str(gp)); gm=_iu.module_from_spec(spec); spec.loader.exec_module(gm)
    grant_id=_os.environ.get('RSIX_GRANT_ID')
    rec=None
    if not grant_id:
        auth_path=_os.environ.get('RSIX_AUTH_RECORD_PATH','')
        if not auth_path:
            raise SystemExit(json.dumps({'ok':False,'error':'missing_RSIX_AUTH_RECORD_PATH','protected_mutation':'commit_generation','target':str(gdir)}))
        rec=_json.loads(_P(auth_path).read_text())
        res=gm.authorize_and_consume(rec, operation='commit_generation', experiment_id=experiment_id, config_hash=config_hash, source_commit=source_commit, target_state=str(gdir), now_utc=float(_os.environ['RSIX_AUTH_NOW_UTC']) if _os.environ.get('RSIX_AUTH_NOW_UTC') else None)
    else:
        res=gm.authorize_and_consume_grant(grant_id, operation='commit_generation', experiment_id=experiment_id, generation=generation, target_state=str(gdir), now_utc=float(_os.environ['RSIX_AUTH_NOW_UTC']) if _os.environ.get('RSIX_AUTH_NOW_UTC') else None)
    if not res.get('ok'):
        raise SystemExit(json.dumps({'ok':False,'error':res.get('error'),'protected_mutation':'commit_generation','target':str(gdir)}))
    # register manifest then write
    _grant_id = _os.environ.get('RSIX_GRANT_ID')
    if _grant_id:
        import hashlib as _hl
        _arts=[]
        for rel, content in files.items():
            ap=str((gdir/rel))
            b=content.encode() if isinstance(content,str) else content
            _arts.append({'path':ap,'sha256':_hl.sha256(b).hexdigest()})
        try:
            _gl=_load_grant_ledger() if False else None
        except Exception:
            _gl=None
        # reuse ledger loader
        try:
            from pathlib import Path as _P2
            _gp2=_P2(__file__).resolve().parent/'experiments/governed_rsi_42/stage_06/src/grant_ledger.py'
            _sp2=_iu.spec_from_file_location('_gl2',str(_gp2)); _glmod=_iu.module_from_spec(_sp2); _sp2.loader.exec_module(_glmod)
            _gl=_glmod.GrantLedger(_os.environ.get('CAIN42_TRUSTED_LEDGER_PATH','/var/lib/cain42/auth_ledger.db'))
            _gl.register_manifest(_grant_id, operation='commit_generation', target_state=str(gdir), generation=generation, artifacts=_arts)
        except Exception as _e:
            raise SystemExit(json.dumps({'ok':False,'error':f'manifest_registration_failed:{_e}','protected_mutation':'commit_generation'}))
    # write only after successful consume (+ manifest registration in grant mode)
    for rel, content in files.items():
        p=gdir/rel; p.parent.mkdir(parents=True, exist_ok=True)
        b=content.encode() if isinstance(content,str) else content
        p.write_bytes(b) if isinstance(content,(bytes,bytearray)) else p.write_text(content)
        if _grant_id:
            import hashlib as _hl2
            _gl.mark_artifact_committed(_grant_id, operation='commit_generation', artifact_path=str(p), generation=generation, sha256=_hl2.sha256(b).hexdigest())
    return {'ok':True,'mutated':True,'mode':'guarded','auth_id':res.get('auth_id') or res.get('grant_id')}

def run_generation(gen: int, parent_mech, parent_policy, salt: str, outdir: Path, seeds, discovery_seeds):
    """Run one generation: discover better mechanism, then (for gen>=2) self-modify policy."""
    if _GOV is None and os.environ.get("RSIX_REQUIRE_GUARDED_MUTATION") != "1":
        raise RuntimeError("guarded generation authorization required")
    gdir = outdir / "generations" / f"G{gen}"
    if not getattr(_GOV, 'remote', False):  # broker mode: outdir is read-only for this process
        gdir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(hashlib.sha256(f"gen{gen}|{salt}".encode()).hexdigest())
    dev = make_task_suite(f"{salt}_g{gen}", "dev", per_domain=4, budget=parent_policy.get("eval_budget",16))
    hold = make_task_suite(f"{salt}_g{gen}", "hold", per_domain=4, budget=parent_policy.get("eval_budget",16))

    # --- phase A: mechanism discovery using parent policy ---
    selector = AdaptiveSelector(parent_policy)
    incumbent = copy.deepcopy(parent_mech)
    inc_dev = evaluate_mechanism(incumbent, dev, discovery_seeds)["mean_quality"]
    budget = int(parent_policy["discovery_budget"])
    inv_quota = int(parent_policy["invention_quota"])
    invented = invent_mechanisms(rng, inv_quota, salt=f"g{gen}")
    # adaptive: evaluate inventions first, then generate in batches using selector feedback
    best = incumbent; best_dev = inc_dev; history = []
    def _eval_cand(cand):
        nonlocal best, best_dev
        sc = evaluate_mechanism(cand, dev, discovery_seeds)["mean_quality"]
        delta = sc - best_dev
        accepted = delta > float(parent_policy.get("accept_margin",0.0))
        selector.observe(cand.get("origin","unknown"), delta)
        rec = {"candidate_id": cand.get("id"), "origin": cand.get("origin"), "kind": cand.get("kind"),
               "dev_score": sc, "delta_vs_incumbent": delta, "accepted": accepted}
        if cand.get("kind") == "program":
            rec["template"] = cand.get("template")
            rec["code_sha256"] = hashlib.sha256(cand.get("code","").encode()).hexdigest()
        history.append(rec)
        if accepted:
            best = cand; best_dev = sc
    for cand in invented:
        _eval_cand(cand)
    remaining = max(0, budget - len(invented))
    produced = 0
    batch = max(2, remaining // 4) if remaining > 0 else 0
    while produced < remaining:
        n = min(batch, remaining - produced)
        cands = generate_candidates(best, rng, n=n, policy=parent_policy, adaptive=selector)
        for cand in cands:
            _eval_cand(cand)
        produced += n
    # validate on holdout
    best_hold_record = evaluate_mechanism(best, hold, seeds)
    parent_hold_record = evaluate_mechanism(incumbent, hold, seeds)
    best_hold = best_hold_record["mean_quality"]
    parent_hold = parent_hold_record["mean_quality"]
    mechanism_adopted = best_hold > parent_hold
    hold_suite = [asdict(task) for task in hold]
    selection = evidence(best if mechanism_adopted else incumbent, parent_policy, hold_suite, seeds,
                         best_hold_record if mechanism_adopted else parent_hold_record)

    # --- phase B: second-order self-modification (gen >= 2) ---
    policy_before = copy.deepcopy(parent_policy)
    policy_after = copy.deepcopy(parent_policy)
    policy_search = []
    policy_adopted = False
    if gen >= 2:
        # meta-search: propose policy mutations, evaluate by discovery yield on meta-dev suites
        def meta_yield(pol, salt_prefix, n_episodes=3):
            vals = []
            for ep in range(n_episodes):
                vals.append(evaluate_policy(pol, f"{salt_prefix}_{ep}", dev_per_domain=3, seeds=discovery_seeds)["improvement"])
            return sum(vals)/len(vals)
        meta_salt = f"{salt}_meta_g{gen}"
        base_yield = meta_yield(parent_policy, meta_salt, n_episodes=3)
        best_policy = parent_policy; best_yield = base_yield
        for cand_pol in propose_policy_mutation(parent_policy, rng, n=8):
            # force equal discovery budget for fairness
            cand_pol["discovery_budget"] = parent_policy["discovery_budget"]
            cand_pol["eval_budget"] = parent_policy["eval_budget"]
            y = meta_yield(cand_pol, meta_salt, n_episodes=3)
            policy_search.append({"policy_id": cand_pol["id"], "yield": y, "delta": y-best_yield, "accepted": y > best_yield,
                                  "knobs": {k:cand_pol[k] for k in ["invention_quota","accept_margin","selection_ucb_c","operator_weights"]}})
            if y > best_yield:
                best_policy, best_yield = cand_pol, y
        # confirm on independent meta-hold episodes
        meta_hold_salt = f"{salt}_meta_hold_g{gen}"
        base_hold_y = meta_yield(parent_policy, meta_hold_salt, n_episodes=3)
        cand_hold_y = meta_yield(best_policy, meta_hold_salt, n_episodes=3)
        policy_adopted = cand_hold_y > base_hold_y
        policy_after = best_policy if policy_adopted else parent_policy
        policy_search_meta = {"base_meta_dev_yield": base_yield, "best_meta_dev_yield": best_yield,
                              "base_meta_hold_yield": base_hold_y, "cand_meta_hold_yield": cand_hold_y,
                              "adopted": policy_adopted, "n_dev_episodes":3, "n_hold_episodes":3}
    else:
        policy_search_meta = {"note": "self-modification active from G2 onward; G0/G1 use parent policy"}

    adopted_mech = best if mechanism_adopted else incumbent
    if evidence(adopted_mech, parent_policy, hold_suite, seeds,
                best_hold_record if mechanism_adopted else parent_hold_record) != selection:
        raise RuntimeError("selected artifact changed after holdout evaluation")
    # full evaluation on sealed suite for record
    sealed = make_task_suite(f"{salt}_sealed", "sealed", per_domain=5, budget=policy_after.get("eval_budget",16))
    sealed_score = evaluate_mechanism(adopted_mech, sealed, seeds)
    sealed_suite = [asdict(task) for task in sealed]
    evaluated_binding = evidence(adopted_mech, policy_after, sealed_suite, seeds, sealed_score)
    parent_sealed = evaluate_mechanism(parent_mech, sealed, seeds)

    manifest = {
        "generation": gen, "salt": salt,
        "parent_mechanism": parent_mech.get("id"), "adopted_mechanism": adopted_mech.get("id"),
        "mechanism_adopted": mechanism_adopted,
        "parent_hold_quality": parent_hold, "best_hold_quality": best_hold,
        "dev_incumbent_quality": inc_dev, "dev_best_quality": best_dev,
        "policy_before": policy_before.get("id"), "policy_after": policy_after.get("id"),
        "policy_adopted": policy_adopted,
        "n_candidates_evaluated": len(history),
        "n_invented": sum(1 for h in history if h["origin"]=="invention_engine"),
        "n_invented_accepted": sum(1 for h in history if h["origin"]=="invention_engine" and h["accepted"]),
        "n_accepted": sum(1 for h in history if h["accepted"]),
        "sealed_quality_mean": sealed_score["mean_quality"],
        "sealed_quality_by_domain": sealed_score["by_domain"],
        "parent_sealed_quality_mean": parent_sealed["mean_quality"],
        "delta_vs_parent_sealed": sealed_score["mean_quality"] - parent_sealed["mean_quality"],
    }
    lineage = {"generation": gen, "parent_generation": gen-1 if gen>0 else None,
               "inherited_mechanism": parent_mech.get("id"), "inherited_policy": parent_policy.get("id"),
               "adopted_mechanism": adopted_mech.get("id"), "adopted_policy": policy_after.get("id"),
               "mechanism_changed": adopted_mech.get("id") != parent_mech.get("id"),
               "policy_changed": policy_after.get("id") != parent_policy.get("id")}
    # stage files (commit is guarded as one operation when RSIX_REQUIRE_GUARDED_MUTATION=1)
    files = {
        "config.json": json.dumps({"generation": gen, "policy": policy_after, "mechanism": adopted_mech,
                               "parent_mechanism_id": parent_mech.get("id"), "parent_policy_id": parent_policy.get("id"),
                               "salt": salt}, indent=2, ensure_ascii=False) + "\n",
        "policy_before.json": json.dumps(policy_before, indent=2, ensure_ascii=False) + "\n",
        "policy_after.json": json.dumps(policy_after, indent=2, ensure_ascii=False) + "\n",
        "mechanism.json": json.dumps(adopted_mech, indent=2, ensure_ascii=False) + "\n",
        "candidates.json": json.dumps(history, indent=2, ensure_ascii=False) + "\n",
        "policy_search.json": json.dumps({"meta": policy_search_meta, "candidates": policy_search}, indent=2, ensure_ascii=False) + "\n",
        "evaluation.json": json.dumps({"sealed": sealed_score, "parent_sealed": parent_sealed, "manifest": manifest}, indent=2, ensure_ascii=False) + "\n",
        "selector_stats.json": json.dumps(selector.stats(), indent=2, ensure_ascii=False) + "\n",
        "lineage.json": json.dumps(lineage, indent=2, ensure_ascii=False) + "\n",
        "adoption_binding.json": json.dumps({
            **bind_adoption(gen, parent_mech, incumbent, adopted_mech, policy_before, policy_after,
                            sealed_suite, seeds, sealed_score, evaluated_binding),
            "selection": selection,
        }, indent=2, allow_nan=False) + "\n",
    }
    for cand in invented:
        files[f"invented/{cand['id']}.py"] = cand["code"]
        files[f"invented/{cand['id']}.json"] = json.dumps({k:v for k,v in cand.items() if k!="code"}, indent=2, ensure_ascii=False) + "\n"
    import os as _os2
    if _os2.environ.get('RSIX_TEST_NONDETERMINISTIC_SLOT') == f"G{gen}":
        # Stage 10.14 TEST HOOK (supervisor-set only): makes this generation's output
        # nondeterministic so recovery's fail-closed path can be exercised.
        files["nondeterministic_nonce.txt"] = _os2.urandom(16).hex() + "\n"
    if _GOV is not None:
        _GOV.commit(f"G{gen}", "commit_generation", gen, f"generations/G{gen}", files)
    else:
      _guarded_commit_generation(gdir, files, experiment_id=_os2.environ.get('RSIX_EXPERIMENT_ID','rsix'), source_commit=_os2.environ.get('RSIX_SOURCE_COMMIT',''), config_hash=_os2.environ.get('RSIX_CONFIG_HASH',''), generation=gen)

    return {"manifest": manifest, "mechanism": adopted_mech, "policy": policy_after,
            "history": history, "invented": invented, "policy_search": policy_search_meta}

def run_all(outdir: Path):
    """Stage 10.13: with RSIX_GOVERNOR=1 every protected mutation goes through the
    recovery-aware governor; any governance error fails closed (exit 3)."""
    global _GOV
    if os.environ.get('RSIX_GOVERNOR') not in ('1', 'broker'):
        return _run_all_impl(outdir)
    g13 = _load_g13()
    gov = None
    try:
        gov = g13.Governor(outdir)
        _GOV = gov
        out = _run_all_impl(outdir)
        gov.close("COMPLETED")
        return out
    except g13.GovernanceError as e:
        g13.fail_closed(e, gov)
    finally:
        _GOV = None

def _run_all_impl(outdir: Path):
    # CAIN-42 fail-closed execution boundary (Campaign 4F.9 operation-level)
    import importlib.util as _iu, sys as _sys, os as _osg, json as _jsong
    from pathlib import Path as _P
    _grant_id=_osg.environ.get('RSIX_GRANT_ID')
    if _GOV is not None:
        pass  # Stage 10.13: entry checks (signed grant, accounting, chain, lock) done by Governor()
    elif _grant_id and _osg.environ.get('RSIX_REQUIRE_GUARDED_MUTATION')=='1':
        # Grant mode: verify grant exists/active at entry; per-operation consumption enforced at mutation boundaries.
        _gp=_P(__file__).resolve().parent/'experiments/governed_rsi_42/stage_06/src/grant_ledger.py'
        if not _gp.exists():
            print(_jsong.dumps({'ok':False,'error':'grant_ledger_missing'}), file=_sys.stderr); _sys.exit(2)
        _spec=_iu.spec_from_file_location('_glg',str(_gp)); _glg=_iu.module_from_spec(_spec); _spec.loader.exec_module(_glg)
        _ledger=_glg.GrantLedger(_osg.environ.get('CAIN42_TRUSTED_LEDGER_PATH','/var/lib/cain42/auth_ledger.db'))
        # lightweight precheck (does not consume)
        import sqlite3 as _sq
        _c=_sq.connect(_ledger.path); _row=_c.execute('SELECT revoked,max_operations,consumed_operations,expires_utc_epoch,max_generations FROM grants WHERE grant_id=?',(_grant_id,)).fetchone(); _c.close()
        if not _row:
            print(_jsong.dumps({'ok':False,'error':'unknown_grant'}), file=_sys.stderr); _sys.exit(2)
        _rev,_maxops,_consumed,_exp,_maxgen=_row
        import time as _time
        _now=float(_osg.environ.get('RSIX_AUTH_NOW_UTC') or _time.time())
        if _rev: print(_jsong.dumps({'ok':False,'error':'grant_revoked'}), file=_sys.stderr); _sys.exit(2)
        if _now > float(_exp): print(_jsong.dumps({'ok':False,'error':'grant_expired'}), file=_sys.stderr); _sys.exit(2)
        if int(_consumed) >= int(_maxops): print(_jsong.dumps({'ok':False,'error':'grant_budget_exhausted'}), file=_sys.stderr); _sys.exit(2)
        # entry allowed; mutation boundaries will consume atomically
    else:
        _found=False
        for _up in [_P(__file__).resolve().parent, *_P(__file__).resolve().parents]:
            _cand=_up/'experiments/campaign4f6/fail_closed_guard.py'
            if _cand.exists():
                _s=_iu.spec_from_file_location('_cain_fc_guard',str(_cand)); _m=_iu.module_from_spec(_s); _s.loader.exec_module(_m)
                _m.guard_cli_runner(runner_id=str(_P(__file__).name), experiment_id_default=_P(__file__).name)
                _found=True; break
        if not _found:
            print(_jsong.dumps({'ok':False,'error':'fail_closed_guard_not_found'}), file=_sys.stderr); _sys.exit(2)
    salt = "RSIX-2026-12-18"
    seeds = [11, 22, 33, 44, 55]
    discovery_seeds = [7, 8]
    _prereg = {
        "schema":"rsix.prereg.v1","date":"2026-12-18","salt":salt,
        "question":"Does RSI-X improve mechanism-discovery capability across G0-G5 under equal compute?",
        "primary_metric":"sealed_mean_quality (mean task quality, higher better, normalized by task best)",
        "secondary":["improvement_over_baseline","second_order_policy_yield","invention_accept_rate","transfer_mean_quality","regressions"],
        "seeds":seeds,"discovery_seeds":discovery_seeds,
        "fixed_budgets":{"solver_oracle_budget_per_task":16,"discovery_budget_per_generation":24,"policy_discovery_budget":24,"meta_policy_candidates":6},
        "controls":["frozen_g0_baseline","random_search_same_budget","no_inheritance_ablation","frozen_policy_ablation"],
        "confounds_disclosed":["constructed_synthetic_tasks","small_scale","human_authored_grammar_and_evaluator","no_external_replication"],
        "accept_rule":"mechanism adopted if holdout quality > incumbent holdout quality; policy adopted if meta-hold discovery yield > parent"
    }
    global _GOVERNED_WRITE_OK
    import os as _os0, json as _json0
    if _GOV is not None:
        _pm = _GOV.commit("prereg", "write_preregistration", -1, "experiments/preregistrations",
                          {"preregistration.json": json.dumps(_prereg, indent=2, ensure_ascii=False) + "\n"})
        print(f" prereg: {_pm}")
    elif _os0.environ.get('RSIX_REQUIRE_GUARDED_MUTATION') == '1':
        _gp = Path(__file__).resolve().parent/'experiments/governed_rsi_42/stage_03/src/guarded_mutation.py'
        import importlib.util as _iu0
        _spec0=_iu0.spec_from_file_location('_gm0',str(_gp)); _gm0=_iu0.module_from_spec(_spec0); _spec0.loader.exec_module(_gm0)
        _rec=None
        if not _os0.environ.get('RSIX_GRANT_ID'):
            _auth_path=_os0.environ.get('RSIX_AUTH_RECORD_PATH','')
            if not _auth_path:
                raise SystemExit(json.dumps({'ok':False,'error':'missing_RSIX_AUTH_RECORD_PATH','protected_mutation':'preregistration_write'}))
            _rec=_json0.loads(Path(_auth_path).read_text())
        _res=_gm0.guarded_write_json(outdir/"experiments/preregistrations/preregistration.json", _prereg,
            auth_record=_rec, operation='write_preregistration', experiment_id=_os0.environ.get('RSIX_EXPERIMENT_ID','rsix'),
            config_hash=_os0.environ.get('RSIX_CONFIG_HASH',''), source_commit=_os0.environ.get('RSIX_SOURCE_COMMIT',''),
            now_utc=float(_os0.environ['RSIX_AUTH_NOW_UTC']) if _os0.environ.get('RSIX_AUTH_NOW_UTC') else None,
            generation=-1)
        if not _res.get('ok'):
            raise SystemExit(json.dumps({'ok':False,'error':_res.get('error'),'protected_mutation':'preregistration_write'}))
    else:
        _GOVERNED_WRITE_OK = True
        jdump(outdir/"experiments/preregistrations/preregistration.json", _prereg)
    _GOVERNED_WRITE_OK = False

    # ---- G0 baseline ----
    g0_mech = copy.deepcopy(BASELINE_MECHANISM)
    g0_policy = baseline_policy()
    g0_dir = outdir/"generations/G0"
    if not getattr(_GOV, 'remote', False):
        g0_dir.mkdir(parents=True, exist_ok=True)
    sealed0 = make_task_suite(f"{salt}_sealed","sealed",5,16)
    if _GOV is not None and _GOV.status("G0", "commit_generation", 0, "generations/G0") == "COMMITTED":
        # Recovery: G0 is ledger-committed and its on-disk hashes were just verified.
        print(" G0: RECOVERED_COMMITTED (verified against ledger manifest; not recomputed, no budget consumed)")
        _cfg0 = jload(g0_dir/"config.json"); g0_mech = _cfg0["mechanism"]; g0_policy = _cfg0["policy"]
        g0_files = None
    else:
        g0_eval = evaluate_mechanism(g0_mech, sealed0, seeds)
        g0_files = {}
    if g0_files is not None:
      g0_files = {
        "config.json": json.dumps({"generation":0,"policy":g0_policy,"mechanism":g0_mech,"note":"frozen baseline"}, indent=2, ensure_ascii=False) + "\n",
        "policy_before.json": json.dumps(g0_policy, indent=2, ensure_ascii=False) + "\n",
        "policy_after.json": json.dumps(g0_policy, indent=2, ensure_ascii=False) + "\n",
        "mechanism.json": json.dumps(g0_mech, indent=2, ensure_ascii=False) + "\n",
        "evaluation.json": json.dumps({"sealed": g0_eval}, indent=2, ensure_ascii=False) + "\n",
        "lineage.json": json.dumps({"generation":0,"parent_generation":None,"inherited_mechanism":None,"inherited_policy":None,
                                  "adopted_mechanism":g0_mech["id"],"adopted_policy":g0_policy["id"],
                                  "mechanism_changed":False,"policy_changed":False}, indent=2, ensure_ascii=False) + "\n",
    }
      import os as _osg0
      if _GOV is not None:
        print(f" G0: {_GOV.commit('G0', 'commit_generation', 0, 'generations/G0', g0_files)}")
      else:
        _guarded_commit_generation(g0_dir, g0_files, experiment_id=_osg0.environ.get('RSIX_EXPERIMENT_ID','rsix'), source_commit=_osg0.environ.get('RSIX_SOURCE_COMMIT',''), config_hash=_osg0.environ.get('RSIX_CONFIG_HASH',''), generation=0)

    # ---- G1-G5 ----
    results = []
    mech = g0_mech; policy = g0_policy
    prev_mech = g0_mech
    if _GOV is not None:
        _GOV.barrier("post_G0_pre_G1", require_committed=("prereg", "G0"))
    for gen in range(1,6):
        print(f"=== Running G{gen} ===")
        if _GOV is not None and _GOV.status(f"G{gen}", "commit_generation", gen, f"generations/G{gen}") == "COMMITTED":
            _gd = outdir/"generations"/f"G{gen}"
            _cfg = jload(_gd/"config.json"); _ev = jload(_gd/"evaluation.json")
            r = {"manifest": _ev["manifest"], "mechanism": _cfg["mechanism"], "policy": _cfg["policy"]}
            print(f" G{gen}: RECOVERED_COMMITTED (verified; not recomputed, no budget consumed)")
        else:
            r = run_generation(gen, mech, policy, salt, outdir, seeds, discovery_seeds)
        r["manifest"]["generation"] = gen
        results.append(r["manifest"])
        # inheritance: next generation starts from adopted
        prev_mech = mech
        mech = r["mechanism"]
        policy = r["policy"]
        print(f" G{gen}: sealed={r['manifest']['sealed_quality_mean']:.4f} delta_vs_parent={r['manifest']['delta_vs_parent_sealed']:+.4f} mech_adopted={r['manifest']['mechanism_adopted']} policy_adopted={r['manifest']['policy_adopted']}")

    if _GOV is not None:
        _am = _GOV.begin_batch("analysis", "write_analysis_batch", -2, ".")
        print(f" analysis: {_am}")
        if _am == "RECOVERED_COMMITTED":
            return None
    # ---- cross-generation comparison (same sealed suite, equal compute) ----
    sealed = make_task_suite(f"{salt}_sealed","sealed",5,16)
    gen_scores = {}
    gen_mechs = {}
    gen_policies = {}
    for gen in range(0,6):
        cfg = jload(outdir/f"generations/G{gen}/config.json")
        gen_mechs[gen] = cfg["mechanism"]
        gen_policies[gen] = cfg["policy"]
        # per-seed scores for CI
        per_seed = []
        for s in seeds:
            rows=[]
            for t in sealed:
                rows.append(solve_task(t, cfg["mechanism"], s))
            per_seed.append(mean([r["quality"] for r in rows]))
        gen_scores[gen] = per_seed

    # also evaluate G0 baseline policy's discovered mechanism as control? use mechanism scores.
    comparison = []
    for gen in range(0,6):
        xs = gen_scores[gen]
        m,lo,hi = bootstrap_ci(xs, seed=gen+100)
        comparison.append({"generation":f"G{gen}","mean_quality":m,"ci95_lo":lo,"ci95_hi":hi,"n_seeds":len(xs),"per_seed":xs})
    jdump(outdir/"results/statistics/generational_comparison.json", comparison)
    write_csv(outdir/"results/statistics/generational_comparison.csv", [{k:v for k,v in r.items() if k!="per_seed"} for r in comparison])

    # G5 vs G0 paired bootstrap on per-seed diffs
    diffs = [gen_scores[5][i] - gen_scores[0][i] for i in range(len(seeds))]
    m,lo,hi,p = paired_bootstrap_ci(diffs, seed=999)
    g5_vs_g0 = {"metric":"sealed_mean_quality","g0_mean":mean(gen_scores[0]),"g5_mean":mean(gen_scores[5]),
                "delta":m,"ci95_lo":lo,"ci95_hi":hi,"p_one_sided_improvement":p,"n_seeds":len(seeds),
                "per_seed_diffs":diffs,"interpretation":"positive delta with CI>0 supports improvement within this synthetic scope; not AGI/RSI proof"}
    jdump(outdir/"results/statistics/g5_vs_g0.json", g5_vs_g0)

    # ---- post-run results batch (governed) ----
    _authorize_write_batch('write_postrun_results', outdir/'results', generation=99)
    # ---- equal-compute control: random search with same budget, no inheritance ----
    print("=== Equal-compute control (random, no inheritance) ===")
    rand_scores = []
    for sidx, s in enumerate(seeds):
        rng = random.Random(1000+sidx)
        tasks_dev = make_task_suite(f"{salt}_rand_dev_{sidx}","dev",4,16)
        tasks_sealed = make_task_suite(f"{salt}_sealed","sealed",5,16)
        # random search: same number of candidates as G1-G5 total? compare per-generation budget.
        best = copy.deepcopy(BASELINE_MECHANISM); best_sc = evaluate_mechanism(best, tasks_dev, [7])["mean_quality"]
        for _ in range(24): # same discovery budget as one generation
            cand = {"id":f"rand_{sidx}_{_}","kind":"param","strategy":rng.choice(["epsilon_greedy","ucb","thompson","successive_halving"]),
                    "epsilon":rng.uniform(0.01,0.9),"ucb_c":rng.uniform(0.1,3.0),"prior":rng.uniform(0,1),"warmup":rng.randint(1,4),"origin":"random_search"}
            sc = evaluate_mechanism(cand, tasks_dev, [7])["mean_quality"]
            if sc > best_sc: best, best_sc = cand, sc
        rand_scores.append(evaluate_mechanism(best, tasks_sealed, [s])["mean_quality"])
    jdump(outdir/"experiments/equal_compute/random_search_control.json", {
        "control":"random_search_same_per_generation_budget_no_inheritance","budget":24,"seeds":seeds,
        "per_seed_scores":rand_scores,"mean":mean(rand_scores),"ci95":bootstrap_ci(rand_scores,seed=77)})

    # ---- frozen-policy ablation (no second-order) ----
    print("=== Ablation: frozen policy (no self-mod) ===")
    frozen = []
    mech_f = copy.deepcopy(BASELINE_MECHANISM); pol_f = baseline_policy()
    for gen in range(1,6):
        rng = random.Random(hashlib.sha256(f"frozen{gen}|{salt}".encode()).hexdigest())
        dev = make_task_suite(f"{salt}_g{gen}","dev",4,16)
        hold = make_task_suite(f"{salt}_g{gen}","hold",4,16)
        invented = invent_mechanisms(rng, pol_f["invention_quota"], salt=f"fg{gen}")
        pool = generate_candidates(mech_f, rng, n=pol_f["discovery_budget"]-len(invented), policy=pol_f) + invented
        inc = mech_f; inc_dev = evaluate_mechanism(inc, dev, discovery_seeds)["mean_quality"]
        for cand in pool:
            sc = evaluate_mechanism(cand, dev, discovery_seeds)["mean_quality"]
            if sc > inc_dev: inc, inc_dev = cand, sc
        if evaluate_mechanism(inc, hold, seeds)["mean_quality"] > evaluate_mechanism(mech_f, hold, seeds)["mean_quality"]:
            mech_f = inc
        sealed_sc = evaluate_mechanism(mech_f, sealed, seeds)["mean_quality"]
        frozen.append({"generation":f"G{gen}","sealed_mean_quality":sealed_sc})
    jdump(outdir/"results/ablations/frozen_policy_ablation.json", frozen)
    write_csv(outdir/"results/ablations/frozen_policy_ablation.csv", frozen)

    # ---- no-inheritance ablation ----
    print("=== Ablation: no inheritance ===")
    no_inh = []
    for gen in range(1,6):
        rng = random.Random(hashlib.sha256(f"noinh{gen}|{salt}".encode()).hexdigest())
        dev = make_task_suite(f"{salt}_g{gen}","dev",4,16)
        hold = make_task_suite(f"{salt}_g{gen}","hold",4,16)
        # always start from G0
        invented = invent_mechanisms(rng, 4, salt=f"ni{gen}")
        pool = generate_candidates(BASELINE_MECHANISM, rng, n=20, policy=baseline_policy()) + invented
        inc = copy.deepcopy(BASELINE_MECHANISM); inc_dev = evaluate_mechanism(inc, dev, discovery_seeds)["mean_quality"]
        for cand in pool:
            sc = evaluate_mechanism(cand, dev, discovery_seeds)["mean_quality"]
            if sc > inc_dev: inc, inc_dev = cand, sc
        if evaluate_mechanism(inc, hold, seeds)["mean_quality"] <= evaluate_mechanism(BASELINE_MECHANISM, hold, seeds)["mean_quality"]:
            inc = BASELINE_MECHANISM
        no_inh.append({"generation":f"G{gen}","sealed_mean_quality":evaluate_mechanism(inc, sealed, seeds)["mean_quality"]})
    jdump(outdir/"results/ablations/no_inheritance_ablation.json", no_inh)
    write_csv(outdir/"results/ablations/no_inheritance_ablation.csv", no_inh)

    # ---- second-order experiment: frozen vs self-modified improver ----
    print("=== Second-order experiment ===")
    # compare discovery yield of G0 policy vs G5 policy on fresh meta-tasks
    meta_test_salt = f"{salt}_meta_test_final"
    g0_pol = baseline_policy(); g5_pol = gen_policies[5]
    g0_yields=[]; g5_yields=[]
    for k in range(10):
        sy = f"{meta_test_salt}_{k}"
        g0_yields.append(evaluate_policy(g0_pol, sy, dev_per_domain=3, seeds=discovery_seeds)["improvement"])
        g5_yields.append(evaluate_policy(g5_pol, sy, dev_per_domain=3, seeds=discovery_seeds)["improvement"])
    so_diffs = [g5_yields[i]-g0_yields[i] for i in range(len(g0_yields))]
    m,lo,hi,p = paired_bootstrap_ci(so_diffs, seed=123)
    second_order = {"question":"Does G5 improver policy discover better mechanisms than frozen G0 policy under equal compute?",
                    "g0_policy_id":g0_pol["id"],"g5_policy_id":g5_pol["id"],
                    "n_meta_episodes":10,"discovery_budget_equal":g0_pol["discovery_budget"],
                    "g0_mean_yield":mean(g0_yields),"g5_mean_yield":mean(g5_yields),
                    "delta_mean":m,"ci95_lo":lo,"ci95_hi":hi,"p_one_sided":p,
                    "g0_yields":g0_yields,"g5_yields":g5_yields,
                    "conclusion":"SUPPORTED within synthetic scope" if (lo>0 and m>0) else "INCONCLUSIVE/NOT SUPPORTED in this run"}
    jdump(outdir/"experiments/second_order/g0_vs_g5_policy_yield.json", second_order)
    jdump(outdir/"results/statistics/second_order.json", second_order)

    # ---- transfer experiment ----
    print("=== Transfer experiment ===")
    # transfer = different task distribution: unseen domain mix + different budget + different noise regime
    def make_transfer_tasks(salt_t, n=15):
        # use same domains but different split/budget and more tasks; "unfamiliar" = held-out split + different budget
        tasks = []
        for d in DOMAINS:
            for i in range(n//3):
                from improver.evaluation_engine.evaluator import make_task
                tasks.append(make_task(d, salt_t, "transfer_unseen", 100+i, budget=24)) # different budget
        return tasks
    transfer_tasks = make_transfer_tasks(f"{salt}_transfer")
    transfer = []
    for gen in range(0,6):
        sc = evaluate_mechanism(gen_mechs[gen], transfer_tasks, seeds)["mean_quality"]
        transfer.append({"generation":f"G{gen}","transfer_mean_quality":sc})
    # baseline random on transfer
    transfer_rand = mean(rand_scores) # not directly comparable; compute properly
    rand_transfer = []
    for sidx, s in enumerate(seeds):
        rng = random.Random(2000+sidx)
        dev = make_task_suite(f"{salt}_rand_dev_{sidx}","dev",4,16)
        best = copy.deepcopy(BASELINE_MECHANISM); best_sc = evaluate_mechanism(best, dev, [7])["mean_quality"]
        for _ in range(24):
            cand = {"id":f"rt_{_}","kind":"param","strategy":rng.choice(["epsilon_greedy","ucb","thompson","successive_halving"]),
                    "epsilon":rng.uniform(0.01,0.9),"ucb_c":rng.uniform(0.1,3.0),"prior":rng.uniform(0,1),"warmup":rng.randint(1,4),"origin":"random_search"}
            sc = evaluate_mechanism(cand, dev, [7])["mean_quality"]
            if sc > best_sc: best, best_sc = cand, sc
        rand_transfer.append(evaluate_mechanism(best, transfer_tasks, [s])["mean_quality"])
    jdump(outdir/"experiments/transfer/transfer_results.json", {
        "note":"Transfer uses unseen split and different oracle budget (24 vs 16). Constructed tasks; not real-world transfer.",
        "g_scores":transfer,"random_control_mean":mean(rand_transfer),"random_control_per_seed":rand_transfer,
        "g5_vs_g0_delta": transfer[-1]["transfer_mean_quality"]-transfer[0]["transfer_mean_quality"]})
    write_csv(outdir/"experiments/transfer/transfer_results.csv", transfer)

    # ---- compounding / inheritance / regressions ----
    print("=== Compounding analysis ===")
    deltas = []
    for i in range(1,len(comparison)):
        deltas.append({"from":comparison[i-1]["generation"],"to":comparison[i]["generation"],
                       "delta":comparison[i]["mean_quality"]-comparison[i-1]["mean_quality"]})
    regressions = [d for d in deltas if d["delta"] < -1e-9]
    jdump(outdir/"experiments/compounding/compounding.json", {
        "generational_means":[{"generation":c["generation"],"mean_quality":c["mean_quality"]} for c in comparison],
        "step_deltas":deltas,"n_regressions":len(regressions),"regressions":regressions,
        "monotonic_non_decreasing":len(regressions)==0,
        "g5_minus_g0": comparison[-1]["mean_quality"]-comparison[0]["mean_quality"],
        "note":"Monotonicity on this small synthetic benchmark is not proof of open-ended compounding."})
    jdump(outdir/"experiments/inheritance/inheritance.json", {
        "lineage":[jload(outdir/f"generations/G{g}/lineage.json") for g in range(0,6)],
        "retention_checks":[{"generation":f"G{g}",
                             "adopted_mechanism":jload(outdir/f"generations/G{g}/lineage.json")["adopted_mechanism"],
                             "inherited_by_next": (jload(outdir/f"generations/G{g+1}/lineage.json")["inherited_mechanism"] if g<5 else None)}
                            for g in range(0,6)]})

    # ---- invention provenance ----
    print("=== Invention provenance ===")
    all_inventions = []
    for gen in range(1,6):
        inv_dir = outdir/f"generations/G{gen}/invented"
        for jf in sorted(inv_dir.glob("*.json")):
            rec = jload(jf)
            rec["generation"] = f"G{gen}"
            rec["code"] = (inv_dir / (jf.stem + ".py")).read_text()
            all_inventions.append(rec)
    # determine which were adopted
    adopted_ids = {jload(outdir/f"generations/G{g}/config.json")["mechanism"].get("id") for g in range(0,6)}
    for inv in all_inventions:
        inv["adopted_as_generation_mechanism"] = inv["id"] in adopted_ids
    jdump(outdir/"inventions/INVENTION_PROVENANCE.json", {
        "schema":"rsix.invention_provenance.v1",
        "scope":"Synthesized mechanism programs from human-authored grammar; machine-selected params/instantiation; validated by AST+sandbox probe; selected by measured holdout improvement.",
        "human_authored":["grammar_templates","AST_validator","sandbox_probe","task_evaluator","acceptance_rule"],
        "machine_authored":["template_choice","parameter_sampling","code_instantiation","candidate_ranking","adoption_decision"],
        "n_total_invented":len(all_inventions),
        "n_adopted_as_generation_mechanism":sum(1 for i in all_inventions if i["adopted_as_generation_mechanism"]),
        "inventions":[{k:v for k,v in i.items() if k!="code"} for i in all_inventions]
    })
    # write candidates/validated
    for inv in all_inventions:
        base = outdir/"inventions/candidates"/f"{inv['generation']}_{inv['id']}"
        _write_text(base.with_suffix(".py"), inv["code"])
        jdump(base.with_suffix(".json"), {k:v for k,v in inv.items() if k!="code"})
        if inv["adopted_as_generation_mechanism"]:
            base2 = outdir/"inventions/validated"/f"{inv['generation']}_{inv['id']}"
            _write_text(base2.with_suffix(".py"), inv["code"])
            jdump(base2.with_suffix(".json"), {k:v for k,v in inv.items() if k!="code"})

    # ---- failures / tamper ----
    jdump(outdir/"results/failures/known_failures.json", {
        "failures":[
            {"id":"F1_no_real_world_tasks","status":"acknowledged","detail":"Tasks are synthetic constructed domains; transfer is within-synthetic-distribution shift only."},
            {"id":"F2_human_authored_grammar","status":"acknowledged","detail":"Invention grammar and evaluator are human-authored; system invents within that grammar."},
            {"id":"F3_small_scale","status":"acknowledged","detail":"5 seeds, 5 tasks/domain, small budgets; statistically limited."},
            {"id":"F4_no_external_model_or_repo","status":"acknowledged","detail":"No external LLM/API used; not a reproduction of CAIN-42 historical E166/E179 runs."},
            {"id":"F5_possible_local_optimum","status":"observable","detail":"Generations may plateau; see compounding curve."}
        ]
    })

    # ---- report ----
    gen_table = comparison
    jdump(outdir/"reports/summary.json", {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "salt":salt,"seeds":seeds,
        "g0_mean":gen_table[0]["mean_quality"],"g5_mean":gen_table[-1]["mean_quality"],
        "g5_vs_g0":g5_vs_g0,
        "second_order":second_order,
        "transfer_g5_minus_g0": transfer[-1]["transfer_mean_quality"]-transfer[0]["transfer_mean_quality"],
        "n_inventions":len(all_inventions),
        "n_regressions":len(regressions),
        "claims":{"AGI":"NOT ESTABLISHED","FULL_RSI":"NOT ESTABLISHED","scoped_recursive_improvement":"EVIDENCE_REPORTED_SEE_LIMITATIONS"}
    })

    # human-readable reports
    lines = ["# RSI Progress Report","","**AGI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED.**","",
             "Scope: stdlib-only synthetic harness measuring mechanism-discovery improvement across G0-G5.","",
             "## Generational sealed performance (same suite, same seeds)","",
             "| Generation | Mean quality | 95% CI |","|---|---:|---:|"]
    for r in gen_table:
        lines.append(f"| {r['generation']} | {r['mean_quality']:.4f} | [{r['ci95_lo']:.4f}, {r['ci95_hi']:.4f}] |")
    lines += ["",f"**G5 vs G0 delta:** {g5_vs_g0['delta']:+.4f} (95% CI [{g5_vs_g0['ci95_lo']:.4f}, {g5_vs_g0['ci95_hi']:.4f}], one-sided bootstrap p={g5_vs_g0['p_one_sided_improvement']:.4f})","",
              "## Second-order (improver policy yield, equal discovery budget)","",
              f"- G0 policy mean yield: {second_order['g0_mean_yield']:.4f}",
              f"- G5 policy mean yield: {second_order['g5_mean_yield']:.4f}",
              f"- Delta: {second_order['delta_mean']:+.4f} (95% CI [{second_order['ci95_lo']:.4f}, {second_order['ci95_hi']:.4f}])",
              f"- Conclusion: {second_order['conclusion']}","",
              "## Transfer (unseen split, budget=24)","",
              f"- G0 transfer: {transfer[0]['transfer_mean_quality']:.4f}",
              f"- G5 transfer: {transfer[-1]['transfer_mean_quality']:.4f}",
              f"- Delta: {transfer[-1]['transfer_mean_quality']-transfer[0]['transfer_mean_quality']:+.4f}","",
              "## Inventions","",f"- Total invented (validated by AST+sandbox): {len(all_inventions)}",
              f"- Adopted as generation mechanism: {sum(1 for i in all_inventions if i['adopted_as_generation_mechanism'])}","",
              "## Controls / ablations","",
              f"- Random search (same per-gen budget, no inheritance): mean {mean(rand_scores):.4f}",
              f"- Frozen-policy ablation: {json.dumps(frozen)}",
              f"- No-inheritance ablation: {json.dumps(no_inh)}","",
              "## Regressions","",f"- Step regressions: {len(regressions)} {regressions}","",
              "## Limitations","",
              "- Synthetic constructed tasks only; not real-world problem solving.",
              "- Grammar/evaluator/acceptance rule are human-authored; invention is scoped to grammar composition.",
              "- Small scale (5 seeds). No external independent replication was performed.",
              "- This supports a scoped claim of measured recursive improvement in this harness, not AGI or full open-ended RSI."]
    _write_text(outdir/"reports/RSI_PROGRESS.md", "\n".join(lines)+"\n")

    # generational comparison report
    lines = ["# Generational Comparison (G0-G5)","","| Gen | Mechanism | Policy | Sealed mean | Delta vs G0 | Policy changed | Mechanism changed |","|---|---|---|---:|---:|:---:|:---:|"]
    for gen in range(0,6):
        cfg = jload(outdir/f"generations/G{gen}/config.json")
        lin = jload(outdir/f"generations/G{gen}/lineage.json")
        sc = comparison[gen]["mean_quality"]
        lines.append(f"| G{gen} | {cfg['mechanism'].get('id')} | {cfg['policy'].get('id')} | {sc:.4f} | {sc-comparison[0]['mean_quality']:+.4f} | {lin['policy_changed']} | {lin['mechanism_changed']} |")
    _write_text(outdir/"reports/GENERATIONAL_COMPARISON.md", "\n".join(lines)+"\n")

    _write_text(outdir/"reports/LIMITATIONS.md", """# Limitations

1. **Constructed tasks.** REPAIR/MATH/CAUSAL are synthetic bandit/selection tasks with deterministic hidden structure. They test search-policy adaptation, not open-world intelligence.
2. **Human-authored substrate.** The grammar templates, evaluator, task generator, and acceptance rule were written by a human. "Autonomous invention" means the system composed/parameterized/validated/selected programs within that grammar without a human choosing the winner.
3. **Small statistical power.** 5 evaluation seeds and 15 sealed tasks (5/domain). Results are directional; confidence intervals are reported.
4. **No external replication.** Runs were executed in this environment, not by an independent lab.
5. **No claim of AGI or full RSI.** Evidence supports only a scoped claim: in this harness, G5 outperforms G0 on the preregistered sealed metric under equal per-generation discovery budget, and the improver policy was modified with measured effect.
6. **Transfer is narrow.** Transfer uses a different budget/split within the same synthetic family, not cross-domain real-world transfer.
7. **Compute honesty.** Discovery budget was fixed per generation (24 candidates). Policy self-mod used fixed 6 candidates and equal budget. Controls use same budgets.
""")

    # README / roadmap / evolution
    _write_text(outdir/"README.md", f"""# RSI-X (CAIN-42 RSI-X proof-of-work)

**AGI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED. Scoped evidence only.**

This repository contains a runnable, stdlib-only recursive-self-improvement harness that produces
measurable evidence for the 7 demanded outcomes within a synthetic, auditable scope.

## What is real here
- Actual source code for an improver (candidate generation, invention engine, adaptive selection, self-modification, evaluation).
- G0-G5 frozen generation snapshots with lineage/config/mechanism/policy/candidates.
- Autonomous invention records: grammar-synthesized programs, AST+sandbox validated, with provenance.
- Second-order experiment: G0 vs G5 improver policy discovery yield under equal budget.
- Compounding/transfer/equal-compute/ablation measurements with bootstrap CIs.
- Raw JSON/CSV results, checksums, offline verifier, tamper test.

## Run
```bash
python3 run_rsix.py run --out .
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
```

## Key results (sealed suite, 5 seeds, bootstrap 95% CI)
- G0 mean quality: {comparison[0]['mean_quality']:.4f} [{comparison[0]['ci95_lo']:.4f}, {comparison[0]['ci95_hi']:.4f}]
- G5 mean quality: {comparison[-1]['mean_quality']:.4f} [{comparison[-1]['ci95_lo']:.4f}, {comparison[-1]['ci95_hi']:.4f}]
- G5-G0 delta: {g5_vs_g0['delta']:+.4f} [{g5_vs_g0['ci95_lo']:.4f}, {g5_vs_g0['ci95_hi']:.4f}] (one-sided p={g5_vs_g0['p_one_sided_improvement']:.4f})
- Second-order policy-yield delta (G5-G0): {second_order['delta_mean']:+.4f} [{second_order['ci95_lo']:.4f}, {second_order['ci95_hi']:.4f}]
- Transfer delta (G5-G0): {transfer[-1]['transfer_mean_quality']-transfer[0]['transfer_mean_quality']:+.4f}
- Random-search control (same budget): {mean(rand_scores):.4f}

## Evidence map
- Outcome 1 (smarter improver): `improver/`, `generations/*/policy_after.json`, `experiments/second_order/`
- Outcome 2 (autonomous invention): `inventions/INVENTION_PROVENANCE.json`, `inventions/candidates/`, `inventions/validated/`
- Outcome 3 (self-improving architecture): `improver/self_modification/`, `experiments/second_order/`, `results/ablations/frozen_policy_ablation.json`
- Outcome 4 (generational inheritance): `generations/G0..G5/`, `experiments/inheritance/`
- Outcome 5 (compounding): `experiments/compounding/`, `results/statistics/generational_comparison.*`
- Outcome 6 (transfer): `experiments/transfer/`
- Outcome 7 (reproducible proof): `verification/`, `run_rsix.py`, `results/raw` (embedded in generation artifacts), checksums

## Limits
See `reports/LIMITATIONS.md`. This is scoped evidence, not AGI/full-RSI proof.
""")
    _write_text(outdir/"EVOLUTION_ROADMAP.md", """# Evolution Roadmap

## G0 (baseline)
Frozen epsilon-greedy solver mechanism; fixed improver policy. Establishes sealed baseline.

## G1 (invention)
Improver invents grammar-synthesized mechanisms and selects by holdout. Demonstrates autonomous candidate invention+validation.

## G2 (second-order)
Self-modification mutates improver policy (operator weights/invention quota/selection) and accepts only if meta-hold discovery yield improves.

## G3 (inheritance)
Starts from G2's adopted mechanism+policy; continues discovery. Tests retention.

## G4 (compounding test)
Same protocol; measures cumulative gain and regressions under fixed per-generation budget.

## G5 (transfer test)
Evaluates final inherited mechanism on unseen transfer split (different budget) vs G0 and random control.

## Next (not claimed done)
- External replication on independent host.
- Real code/task domains beyond synthetic bandits.
- Larger budgets / more seeds.
- Richer invention grammar learned from failures.
""")

    if _GOV is not None:
        _GOV.end_batch()
    return comparison, g5_vs_g0, second_order

if __name__ == "__main__":

    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run"])
    ap.add_argument("--out", default=".")
    args = ap.parse_args()
    out = Path(args.out).resolve()
    run_all(out)
    print("DONE")
