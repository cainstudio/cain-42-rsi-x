#!/usr/bin/env python3
"""The one way to start a campaign. Nothing runs without a token that an approver signed on another machine.

    campaign_run.py freeze  PROTOCOL.json          record the protocol; this is no permission
    campaign_run.py request NAME --to REQUEST.json what the approver has to sign (scripts/sign_campaign.py, on the approver's machine)
    campaign_run.py run     TOKEN.json             check the token, use it up, run the approved commit once, write the receipt, the
                                                   manifest of the experiment and what the run may be used for
    campaign_run.py recover | status               starts whose process is gone get the end UNKNOWN; list all runs
    campaign_run.py revoke  AUTHORIZATION_ID       take an approval back before it is used
    campaign_run.py export  --to FILE              ledger for verification/campaign_receipt_verifier.py

    --ledger DIR    folder outside the repository      --head HASH    last ledger head, needed as soon as the ledger exists; keep it elsewhere
    RSIX_CAMPAIGN_WITNESS_COMMAND   how to reach the witness, for example: ssh witness-host campaign_witness.py HOME
Exit codes: 0 done, 1 the campaign ended without success, 2 wrong use, 3 refused.
"""
import argparse, json, sys
from pathlib import Path
sys.path[:] = [*sys.path[1:], str(Path(__file__).resolve().parents[1])]      # last: a planted random.py must not replace the real one here
from improver.governance import campaign_gate as G


def manifest(folder, receipt):
    """Write experiment_manifest.json beside the receipt. (decision, reasons): what the run may be used for if the receipt also passes the independent verifier."""
    from importlib import util
    spec = util.spec_from_file_location("experiment_manifest", G.ROOT / "verification/experiment_manifest.py"); E = util.module_from_spec(spec); spec.loader.exec_module(E); place = Path(folder) / "runs" / receipt["execution_id"]; f = place / "repo/campaign_result.json"
    try: m = E.derive(receipt, G.frozen(folder, receipt["campaign_id"])[0], G.ROOT, f.read_bytes() if f.is_file() and not f.is_symlink() else None, G.read((place / "measured.json").read_bytes()))
    except (E.V.Bad, OSError, ValueError, TypeError, KeyError, AttributeError, G.NoPermit) as exc: return "INVALID_EXPERIMENT", [f"no manifest: {exc}"]
    (place / "experiment_manifest.json").write_bytes(E.V.canon(m) + b"\n"); return E.decide(m, "PASS")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--ledger", type=Path, required=True); ap.add_argument("--head")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c, arg in (("freeze", "file"), ("request", "name"), ("run", "file"), ("revoke", "id"), ("recover", None), ("status", None), ("export", None)):
        s = sub.add_parser(c)
        if arg: s.add_argument(arg)
        if c in ("request", "export"): s.add_argument("--to", type=Path, required=True)
    a = ap.parse_args(argv)
    try:
        if (a.ledger / "campaigns.sqlite3").exists() and a.cmd != "freeze": G.need(a.head, "ledger_head_needed")
        if a.cmd == "freeze":
            print(G.freeze(a.ledger, G.read(Path(a.file).read_bytes())))
        elif a.cmd == "request":
            r = G.request(a.ledger, a.name, a.head)
            with open(a.to, "x") as f: f.write(json.dumps(r, indent=1) + "\n")
            print("ledger head:", r["binding"]["expected_ledger_head"])
        elif a.cmd == "run":
            receipt, head = G.run(a.ledger, G.read(Path(a.file).read_bytes()), a.head)
            print(json.dumps({"execution_id": receipt["execution_id"], **receipt["execution_accounting"], "receipt_hash": receipt["receipt_hash"]}, indent=1)); print("ledger head:", head); decision, why = manifest(a.ledger, receipt); print("decision, if the independent check agrees:", decision, json.dumps(why))
            return 0 if receipt["execution_accounting"]["terminal_state"] == "COMPLETED" else 1
        else:
            ledger = G.Ledger(a.ledger, a.head)
            if a.cmd == "export":
                with open(a.to, "x") as f: f.write(json.dumps(G.export(a.ledger, a.head)) + "\n")
            elif a.cmd == "revoke": ledger.revoke(a.id)
            elif a.cmd == "recover": print(json.dumps(ledger.recover()))
            else: print(json.dumps([{k: r[k] for k in ("execution_id", "campaign_id", "state")} for r in ledger.runs()], indent=1))
            print("ledger head:", ledger.head)
    except G.NoPermit as exc:
        print("refused:", exc, file=sys.stderr); return 3
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:       # a file that is no valid token is refused as well
        print("refused:", f"{type(exc).__name__}: {exc}", file=sys.stderr); return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
