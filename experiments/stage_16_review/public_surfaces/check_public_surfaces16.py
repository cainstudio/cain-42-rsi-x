"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 16: check that the public surfaces (README.md, investors/*.md, EVIDENCE_INDEX.md) state the Stage 15 rev5 status accurately.
Usage: python3 -I -B check_public_surfaces16.py <repo_root_checked_out_at_docs_branch>"""
import json, os, re, sys
R = sys.argv[1]
EXACT = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED"
rd = lambda p: open(os.path.join(R, p), encoding="utf-8").read()
readme, portal, index = rd("README.md"), rd("investors/README.md"), rd("EVIDENCE_INDEX.md")
allp = readme + "".join(rd("investors/" + f) for f in sorted(os.listdir(os.path.join(R, "investors"))) if f.endswith(".md")) + index
need = {
 "exact status string in README": EXACT in readme, "exact status string in portal": EXACT in portal,
 "rev5 is a handoff, not an approved experiment": "external-review handoff, not an approved experiment" in readme and "external-review handoff, not an approved experiment" in portal,
 "published at e96baed": "e96baed" in readme and "e96baed" in portal and "e96baed" in index,
 "no independent scientist has reviewed it": "No independent scientist has reviewed it yet." in readme and "No independent scientist has reviewed it yet." in portal,
 "nine operator decisions unsigned and unanswered": "All nine independent-operator decisions (D1–D9) are **unsigned and unanswered**" in readme and "unsigned and unanswered" in portal,
 "X1–X7 and X9–X16 OPEN": "X1–X7 and X9–X16 are **OPEN**" in readme and "X1–X7 and X9–X16" in portal and "X1–X7, X9–X16 OPEN" in index,
 "X8 NOT TESTABLE within current budget": "is **NOT TESTABLE** within the current budget" in readme and "NOT TESTABLE" in index,
 "nothing run, accessed, granted or frozen": all("No pilot, calibration, confirmatory experiment, oracle call, sealed-domain access, grant or protocol freeze has occurred." in t for t in (readme, portal)),
 "verification is not independent validation": "not independent scientific validation" in readme,
}
POS = re.compile(r"(AGI|SECOND-ORDER RSI|LEVEL E|INDEPENDENT EXTERNAL REPLICATION)\s*:\s*\**\s*(ESTABLISHED|SUPPORTED|ACHIEVED|DEMONSTRATED|VERIFIED)\b")
need["no positive status claim on any public surface"] = not POS.search(allp)
need["no claim of external review having occurred"] = not re.search(r"(?<!no )(?<!not )\b(external|independent) review (has been )?(completed|passed|approved)", allp, re.I)
out = {"passed": sum(need.values()), "total": len(need), "checks": [{"check": k, "pass": v} for k, v in need.items()]}
print(json.dumps(out, indent=1, ensure_ascii=False)); sys.exit(0 if out["passed"] == out["total"] else 1)
