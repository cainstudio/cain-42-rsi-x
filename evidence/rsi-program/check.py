#!/usr/bin/env python3
"""Builds and checks the hashes, sources and quoted numbers of this folder. Standard library only. Needs a clone with all branches.

python3 check.py           check everything (exit 1 on any problem)
python3 check.py --write   write MACHINE_VERIFIABLE_EVIDENCE_MANIFEST.json and SHA256SUMS first
A PASS means the documents match their sources. It says nothing about whether the science is right.
"""
import hashlib, json, math, re, statistics as S, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MANIFEST, SUMS = HERE / "MACHINE_VERIFIABLE_EVIDENCE_MANIFEST.json", HERE / "SHA256SUMS"
DOCS = {"RSI_SCIENTIFIC_STATUS.md": ["historical evidence", "new exploratory findings", "known limitations"],
        "RSI_EVIDENCE_GAP_MATRIX.md": ["historical evidence", "new exploratory findings", "unexecuted work"],
        "RSI_CONFIRMATORY_PREREGISTRATION.md": ["proposed experiments", "unexecuted work"],
        "RSI_EXPERIMENTAL_PROTOCOL.md": ["proposed experiments", "verified facts", "unexecuted work"],
        "PROPRIETARY_IP_PROTECTION_POLICY.md": ["verified facts", "excluded proprietary material"],
        "CONTROLLED_AUDIT_PROTOCOL_S1_S2.md": ["unexecuted work", "excluded proprietary material"],
        "PUBLIC_PRIVATE_CERTIFICATION_BOUNDARIES.md": ["historical evidence", "known limitations"],
        "STAGE_20_31_EXECUTION_REPORT.md": ["verified facts", "unexecuted work", "known limitations"]}
STAGE20 = "evidence/rsix/stage20/"
S32 = STAGE20 + "stage20.32-measurable-improvement/"
LINKED = [STAGE20 + "RSI_SECOND_ORDER_IMPROVEMENT_SPEC.md", STAGE20 + "STAGE_42_ROADMAP.md"]
PEER = "f6231c05da98bf2e649fdf29a16ca7be07d5bda6"
SOURCES = {  # name: (commit, path)
    "pilot": (PEER, "experiments/campaign4_dev/dev_pilot_results.json"),
    "pilot_code": (PEER, "improver/policy_search/search.py"),
    "second_order_correction": (PEER, "experiments/second_order_correction_2026-12-23/README.md"),
    "stage11": ("fb75a2dceeca7d2641a1d1a221c7ada7f42b4c5a", "experiments/stage_11/STAGE_11_STATUS.md"),
    "stage12": ("9efed0e8d12cb24c92a90a7b8de5823f2b3c34a2", "experiments/stage_12/STAGE_12_STATUS.md"),
    "stage13": ("3f626d52df8ff55cc6447eaf8cef4287922f60a2", "experiments/stage_13/evidence/main_1fe732d/REPORT.md"),
    "stage14": ("171aca5dc2006e7901f456578753026236a63076", "experiments/stage_14/STAGE_14_DIAGNOSTIC_REPORT.md"),
    "stage20_preregistration": ("0bdb0a2", "experiments/stage_20/PREREGISTRATION.md"),
    "stage20_2_state": ("0bdb0a2", "experiments/stage_20/development/stage20_2/FIRST_FRESH_EVIDENCE.json"),
    "sesoi_protocol": ("824c73a", "experiments/stage25_35/SESOI_REVIEW_PROTOCOL.md"),
    "stage20_32_result": (PEER, S32 + "RESULT.txt"),
    "stage20_32_lineages": (PEER, S32 + "lineages.json"),
    "calibration": (PEER, S32 + "second-order-calibration/calibration.json"),
    "governance_table": (PEER, S32 + "GOVERNANCE_INVARIANTS.md"),
    "second_order_specification": (PEER, LINKED[0]), "roadmap": (PEER, LINKED[1])}
QUOTES = {"stage11": ["+0.037, lower bound +0.026", "+0.022, lower bound +0.007"],
          "stage12": ["`+0.0460` (LB `+0.0348`", "`+0.0223` (LB `+0.0063`", "`+0.0139`"],
          "stage13": ["3/9 criteria pass", "+0.0405 | +0.0359", "+0.0000 | -0.2188 | 0.5379", "7/32 lineages", "17/200 false retains"],
          "stage14": ["about 140"], "stage20_32_result": ["+0.0134 [-0.0007, +0.0274] -> NOT SHOWN"],
          "stage20_2_state": ['"searches": 28', '"required_searches": 96', '"complete_blocks": 0'],
          "sesoi_protocol": ["NOT JUSTIFIED"], "governance_table": ["not connected to RSI-X"]}
FORBIDDEN = [r"gh[pousr]_[A-Za-z0-9]{20,}", r"github_pat_\w{20,}", r"BEGIN [A-Z ]*PRIVATE KEY", r"[\w.]+@[\w-]+\.(com|org|net)",
             r"/root/", r"first proven AGI", r"scientifically proven recursive"]


def sha(raw): return hashlib.sha256(raw).hexdigest()


def blob(name):
    commit, path = SOURCES[name]
    return subprocess.run(["git", "-C", str(ROOT), "cat-file", "blob", f"{commit}:{path}"], check=True, capture_output=True).stdout


def joint_pairs(effect, power, sds, corr):
    """Smallest number of pairs for which two correlated one-sided z tests at 0.05/3 both succeed with the given power."""
    n01 = S.NormalDist(); z = n01.inv_cdf(1 - .05 / 3)
    def both(m):
        h, k = (z - effect * math.sqrt(m) / s for s in sds); lo, hi = h, max(h, 0) + 9; dx = (hi - lo) / 400
        return sum(n01.pdf(x) * (1 - n01.cdf((k - corr * x) / math.sqrt(1 - corr * corr))) * dx for x in (lo + (i + .5) * dx for i in range(400)))
    n = 5
    while n - z * z / 2 <= 2 or both(n - z * z / 2) < power:   # z*z/2 more pairs because the spread is estimated
        n += 1
    return n


def numbers():
    """Everything recomputed from raw data."""
    pilot = json.loads(blob("pilot")); t = pilot["trials"]
    d = [x["guided"]["confirm_mean"] - x["random"]["confirm_mean"] for x in t]
    h = [x["guided"]["hold_mean"] - x["random"]["hold_mean"] for x in t]
    out = {"pilot": {"random_mean": S.fmean(x["random"]["confirm_mean"] for x in t), "guided_mean": S.fmean(x["guided"]["confirm_mean"] for x in t),
                     "difference": S.fmean(d), "difference_shared_tasks": S.fmean(h), "sd_published_divides_by_n": S.pstdev(d), "sd_sample": S.stdev(d),
                     "trials": len(t), "verdict": pilot["verdict"]}}
    pairs = list(json.loads(blob("calibration")).values())
    a, b = ([p["process"][0] - p[o][0] for p in pairs] for o in ("empty", "shuffled"))
    sds, corr = (S.stdev(a), S.stdev(b)), S.correlation(a, b)
    out["calibration"] = {"pairs": len(pairs), "process_minus_empty": S.fmean(a), "process_minus_shuffled": S.fmean(b), "sd": list(sds), "correlation": corr}
    out["pairs_needed_for_both"] = {f"{e}": {f"{p}": [joint_pairs(e, p, sds, corr), joint_pairs(e, p, [s * 1.285 for s in sds], corr)] for p in (.8, .9)} for e in (.01, .02, .03)}
    return json.loads(json.dumps(out, default=float), parse_float=lambda x: round(float(x), 12))


def build():
    return {"schema": "rsix.rsi_program_manifest.v1", "date": "2026-12-25",
            "status": {"RSI": "EXPERIMENTAL", "AGI": "NOT ESTABLISHED", "LEVEL_E": "NOT ESTABLISHED", "independent_external_replications": 0,
                       "confirmatory_preregistration": "DRAFT, NOT FROZEN", "independent_audit_of_this_folder": "NOT PERFORMED"},
            "meaning": "Hashes show that files are unchanged. They do not show that a result is correct.",
            "excluded": "Private engines and withheld bundles are not contained, hashed or described here. Their locations are not listed.",
            "documents": {n: {"sha256": sha((HERE / n).read_bytes()), "contains": c} for n, c in DOCS.items()},
            "linked_documents": {p: sha((ROOT / p).read_bytes()) for p in LINKED},
            "sources": {n: {"commit": c, "path": p, "sha256": sha(blob(n))} for n, (c, p) in SOURCES.items()},
            "recomputed": numbers()}


def main():
    bad = []; ok = 0
    def need(value, text):
        nonlocal ok
        if value: ok += 1
        else: bad.append(text)
    if "--write" in sys.argv:
        MANIFEST.write_text(json.dumps(build(), indent=1) + "\n")
        names = sorted([*DOCS, MANIFEST.name, "check.py", "README.md"])
        SUMS.write_text("".join(f"{sha((HERE / n).read_bytes())}  {n}\n" for n in names))
    now, stored = build(), json.loads(MANIFEST.read_text())
    for key in now: need(now[key] == stored.get(key), f"manifest differs: {key}")
    need(set(now) == set(stored), "manifest has other fields")
    listed = {}
    for line in SUMS.read_text().splitlines():
        digest, name = line.split("  "); listed[name] = digest
        need((HERE / name).is_file() and sha((HERE / name).read_bytes()) == digest, f"hash: {name}")
    need(set(listed) == {p.name for p in HERE.iterdir() if p.is_file()} - {SUMS.name}, "SHA256SUMS does not list exactly the files here")
    for name, texts in QUOTES.items():
        source = blob(name).decode()
        for text in texts: need(text in source, f"not in source {name}: {text}")
    r = now["recomputed"]; status, prereg = ((HERE / n).read_text() for n in ("RSI_SCIENTIFIC_STATUS.md", "RSI_CONFIRMATORY_PREREGISTRATION.md"))
    for key in ("random_mean", "guided_mean", "difference"):
        quoted = re.search({"random_mean": r"random (0\.\d{10,})", "guided_mean": r"guided (0\.\d{10,})", "difference": r"difference (-0\.\d{10,})"}[key], status)
        need(quoted and math.isclose(float(quoted[1]), r["pilot"][key], abs_tol=1e-12), f"pilot number: {key}")
    need(r["pilot"]["verdict"] in status, "pilot verdict missing")
    for e, row in r["pairs_needed_for_both"].items():
        need(f"| {e} | {row['0.8'][0]} [{row['0.8'][1]}] | {row['0.9'][0]} [{row['0.9'][1]}] |" in prereg, f"sample size row {e}: {row}")
    need("NOT FROZEN" in prereg, "preregistration must say NOT FROZEN")
    for p in sorted(HERE.glob("*.md")):
        text = p.read_text()
        for pattern in FORBIDDEN: need(not re.search(pattern, text, re.I), f"{p.name}: forbidden text {pattern}")
        for link in re.findall(r"\]\((?!https?:|#)([^)#]+)", text): need((p.parent / link).exists(), f"{p.name}: broken link {link}")
    print(json.dumps({"ok": not bad, "checks_passed": ok, "problems": bad}, indent=1))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
