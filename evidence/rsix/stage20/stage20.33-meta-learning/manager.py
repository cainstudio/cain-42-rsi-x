#!/usr/bin/env python3
"""Campaign manager: many independent lineages under a frozen protocol and an outside approval.

    manager.py create   DRAFT.json --name explore-nine --strategies all --lineages 10 --searches 8640 --variants 60
    manager.py validate DRAFT.json              complete, consistent, equal to the code?
    manager.py freeze   DRAFT.json              (or `preregister`) store it and its digest; no permission to run
                        --approver-key FILE     name the approver by the public key, if the draft leaves it open
    manager.py request  NAME                    write the request that the approver has to sign
    manager.py run      NAME                    refuses without an approval for exactly this protocol, code and limit
    manager.py status   NAME | list             state, from the registry, the ledger and the files
    manager.py verify   NAME                    recheck every record against the protocol and the receipt
    manager.py report   NAME                    compare the strategies, as the protocol says
    manager.py export   NAME --to FILE          protocol, registry, ledger history and results in one file

A signed ledger is opened only with RSIX_CAMPAIGN_HEAD, the head printed by the command before; keep it somewhere else.
Exit codes: 0 done, 2 refused (protocol, state or files), 3 approval missing or refused, 1 any other error.
`--approver local-dev` lets the program approve itself. It is accepted for small rehearsals only, and never in production mode.
"""
import argparse, datetime, hashlib, json, os, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[3]))
from analyze import table
from campaign import WORLD, one_variant
from decide import decide
from improver.evaluation_engine.security_profile import _git_commit
from improver.governance import authorization as gov
from improver.meta_improver import campaigns as C, lineages as M, policy as P, yields as Y
from stats import interval_many, show


def draft(a):
    names = list(M.STYLES) if a.strategies == "all" else a.strategies.split(",")
    unknown = [n for n in names if n not in M.STYLES]; C.need(not unknown, f"unknown_strategy:{unknown}")
    return {"schema": C.SCHEMA, "name": a.name, "kind": "confirmatory" if a.name.startswith("confirm-") else a.kind, "version": 1, "amends": None, "amendment_reason": None,
            "written": datetime.date.today().isoformat(), "strategies": [{"id": n, "definition": C.strategy_definition(n)} for n in names], "lineages_per_strategy": a.lineages, "searches_per_lineage": a.searches,
            "runs_per_search": P.RUNS, "test_variants_per_family": a.variants, "learning_families": list(Y.FAMILIES), "held_out_families": list(C.W.HELD_OUT),
            "harder_tasks": "the three learning families with 3 more items and limits tightened to 85 percent", "transfers": [], "player": "CompiledPlayer", "code_sha256": C.code_hashes(), "approver_key_sha256": None,
            **{k: "TODO" for k in sorted(C.TEXT)}, **{k: ["TODO"] for k in sorted(C.LISTS)}}


def open_ledger(path, key):
    """A signed ledger that already exists is opened only with its last head, which must be kept somewhere else: this shows a rollback."""
    old = path.exists(); head = os.environ.get("RSIX_CAMPAIGN_HEAD"); C.need(head or not old, "RSIX_CAMPAIGN_HEAD_is_needed: the ledger head printed by the last command")
    return gov.AuthorizationLedger(path, approver_public_key=key, **({"expected_head": head} if old else {}))


def approver(folder, kind):
    folder = folder / "governance"; folder.mkdir(parents=True, exist_ok=True)
    if kind == "local-dev":
        return gov.LocalDevApprover(gov.AuthorizationLedger(folder / "rehearsal.sqlite3"))
    key = os.environ.get("RSIX_APPROVER_PUBLIC_KEY_FILE"); C.need(key and Path(key).exists(), "RSIX_APPROVER_PUBLIC_KEY_FILE_is_needed")
    ledger = open_ledger(folder / "campaigns.sqlite3", Path(key).read_text())
    return gov.SignedApprover(ledger, folder / "approvals")


def ledger_if_any(folder, name):
    p, _ = C.frozen(folder, name); path = folder / "governance" / ("rehearsal.sqlite3" if p["kind"] == "rehearsal" else "campaigns.sqlite3")
    if not path.exists():
        return None
    if p["kind"] == "rehearsal":
        return gov.AuthorizationLedger(path)
    key = os.environ.get("RSIX_APPROVER_PUBLIC_KEY_FILE"); C.need(key and Path(key).exists(), "RSIX_APPROVER_PUBLIC_KEY_FILE_is_needed")
    return open_ledger(path, Path(key).read_text())


def real_commit():
    """The commit this program really is; a label from the environment is not accepted."""
    commit = _git_commit(); C.need(commit, "no_git_commit")
    changed = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all", "--", "*.py", "*.c"], cwd=C.ROOT, capture_output=True, text=True)
    C.need(changed.returncode == 0 and not changed.stdout.strip(), "program_differs_from_the_commit"); return commit


def run(folder, a):
    C.frozen(folder, a.name); who = approver(folder, a.approver); p, digest, permit = C.begin(folder, a.name, who, real_commit()); began = time.time()
    try:
        plan = C.plan(p, digest); M.open_campaign(folder / a.name, plan)
        with ProcessPoolExecutor(a.jobs) as pool:
            for f in as_completed([pool.submit(M.lineage, (str(folder / a.name), plan, row)) for row in plan["lineages"]]):
                f.result()
        _, records = M.load(folder / a.name); arms = {"original": P.original()}; path = folder / a.name / "test.json"
        for row in plan["lineages"]:
            rs = records[row["id"]]; arms[f"{row['arm']}:{row['number']}"] = rs[-1]["policy"]
            if row["arm"] == "full":
                arms[f"scrambled:{row['number']}"] = P.scrambled(rs[-1]["policy"], M.rng_of(a.name, "scramble", row["number"]))
                for g in (1, 2, 3, 4, 6):
                    arms[f"after {g} generations:{row['number']}"] = rs[min(g, len(rs)) - 1]["policy"]
        if not path.exists():
            with ProcessPoolExecutor(a.jobs) as pool:
                rows = list(pool.map(one_variant, [(a.name, f, s, i, arms) for f, s in WORLD for i in range(p["test_variants_per_family"])], chunksize=2))
            partial = path.with_suffix(".tmp"); partial.write_text(json.dumps({"names": a.name, "rows": rows}, separators=(",", ":")) + "\n"); partial.replace(path)
        result, _, _ = C.result_of(folder, p, digest)
    except KeyboardInterrupt:
        raise SystemExit("interrupted: the records are kept; going on needs a new approval")
    except Exception as exc:
        C.finish(who.ledger, permit, {"error": f"{type(exc).__name__}:{exc}"}, 1); raise
    C.finish(who.ledger, permit, result)
    print(json.dumps({**C.state(folder, a.name, who.ledger), "wall_seconds": round(time.time() - began)}, indent=1)); print("ledger head:", C.head(who.ledger))


def report(folder, name):
    p, digest = C.frozen(folder, name); _, records, rows = C.result_of(folder, p, digest); t = table(rows)
    plan = C.plan(p, digest); (folder / name / "summary.json").write_text(json.dumps(M.summary(plan, records), indent=1) + "\n")
    pairs = {}; ids = [s["id"] for s in p["strategies"] if s["id"] != "random"]
    for title, g in t.items():
        control = g["arms"]["random"]["each"]
        pairs[title] = {i: interval_many([a - b for a, b in zip(g["arms"][i]["each"], control)], len(ids)) for i in ids}
    decision = decide(rows, [s["id"] for s in p["strategies"]]) if "full" in ids else None
    (folder / name / "report.json").write_text(json.dumps({"protocol_sha256": digest, "decision": decision, "against_original": t, "against_random_policies_corrected": pairs}, indent=1) + "\n")
    if decision:
        print("DECISION:", decision["verdict"], "" if p["kind"] == "confirmatory" else "(not a confirmation)")
    for title, g in t.items():
        print(f"== {title}: {g['variants']} variants")
        for arm, i in g["arms"].items():
            print(f"  {arm:22} {show(i)} n={i['n']} {i['unit']}")
        for i, x in pairs[title].items():
            print(f"    {i} minus random    {show(x)} corrected for {len(ids)} comparisons")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--folder", type=Path, default=HERE / "campaigns"); sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("create"); s.add_argument("draft", type=Path); s.add_argument("--name", required=True); s.add_argument("--kind", default="exploratory", choices=["exploratory", "rehearsal"]); s.add_argument("--strategies", default="all")
    s.add_argument("--lineages", type=int, required=True); s.add_argument("--searches", type=int, required=True); s.add_argument("--variants", type=int, required=True)
    for c in ("validate", "freeze", "preregister"):
        s = sub.add_parser(c); s.add_argument("draft", type=Path); s.add_argument("--approver-key", type=Path)
    for c in ("request", "run", "status", "verify", "report", "export"):
        s = sub.add_parser(c); s.add_argument("name")
        if c in ("run", "request"):
            s.add_argument("--approver", default="signed", choices=["signed", "local-dev"]); s.add_argument("--jobs", type=int, default=5)
        if c == "export":
            s.add_argument("--to", type=Path, required=True)
    a = ap.parse_args(argv); folder = a.folder.resolve(); folder.mkdir(parents=True, exist_ok=True)
    try:
        if a.cmd == "create":
            with open(a.draft, "x") as f:
                f.write(json.dumps(draft(a), indent=1) + "\n")
            print("draft written; replace every TODO, then validate")
        elif a.cmd in ("validate", "freeze", "preregister"):
            p = json.loads(a.draft.read_text())
            if a.approver_key:
                C.need(isinstance(p, dict) and p.get("approver_key_sha256") is None, "draft_already_names_another_approver"); p["approver_key_sha256"] = hashlib.sha256(a.approver_key.read_bytes()).hexdigest()
            print(C.validate(p) if a.cmd == "validate" else C.freeze(folder, p))
        elif a.cmd == "request":
            C.frozen(folder, a.name); who = approver(folder, "signed"); _, _, _, scope, detail = C.wanted(folder, a.name, who, real_commit())
            try:
                who.approve(gov.EXECUTE, scope, detail); print("an approval is already there")
            except gov.ApprovalDenied as exc:
                print(folder / "governance/approvals" / f"{str(exc).split(':')[1]}.request.json")
            print("ledger head:", C.head(who.ledger))
        elif a.cmd == "run":
            run(folder, a)
        elif a.cmd == "status":
            names = sorted({e["name"] for e in C.registry(folder)}) if a.name == "list" else [a.name]
            for n in names:
                print(n, json.dumps(C.state(folder, n, ledger_if_any(folder, n) if C.state(folder, n)["state"] == "frozen" else None)))
        elif a.cmd == "verify":
            s = C.state(folder, a.name, ledger_if_any(folder, a.name)); print(json.dumps(s, indent=1)); C.need(s["state"] == "verified", s["state"])
        elif a.cmd == "report":
            report(folder, a.name)
        else:
            p, digest = C.frozen(folder, a.name); ledger = ledger_if_any(folder, a.name); C.need(ledger, "never_run"); result, records, rows = C.result_of(folder, p, digest)
            with open(a.to, "x") as f:
                f.write(json.dumps({"protocol": p, "protocol_sha256": digest, "registry": C.registry(folder), "ledger": ledger.export(), "result": result, "records": records, "test": rows}, separators=(",", ":")) + "\n")
    except (gov.ApprovalDenied, gov.AuthorizationError, PermissionError) as exc:
        print("approval:", exc, file=sys.stderr); return 3
    except (C.CampaignError, FileExistsError, FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError, ValueError) as exc:
        print("refused:", f"{type(exc).__name__}: {exc}", file=sys.stderr); return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
