#!/usr/bin/env python3
"""Render EVALUATOR_ADVERSARIAL_TEST_RESULTS.md from the matrix."""
import json
from pathlib import Path

D = Path(__file__).resolve().parent
m = json.loads((D / "ADVERSARIAL_TEST_MATRIX.json").read_text())
S = {s["id"]: s for s in m["scenarios"]}
REQUIRED = [("Candidate with no observations", "A25"), ("Fabricated observations", "A26"), ("Success from the validator only", "A25"),
            ("Duplicate observations", "A27"), ("Replayed observations", "A27"), ("Missing task completion", "A11"),
            ("Malformed result", "A12"), ("Identity manipulation", "A09"), ("Evaluator crash", "A13"),
            ("Evaluator disagreement", "A14"), ("Selective suppression", "A15"), ("Candidate access to labels", "A01"),
            ("Candidate access to labels", "A19")]
c, k = m["counts"], m["controls"]
out = [f"""# Evaluator adversarial test results

**{len(S)} scenarios: {c['PASS']} PASS, {c['PARTIAL']} PARTIAL, {c['FAIL']} FAIL, {c['NOT RUN']} NOT RUN. {m['checks']} checks.** PARTIAL means every check passed but a gap in coverage is disclosed.

The scenarios attack real processes running under separate user accounts. Removing a defence made its scenario fail in {k['effective']} of {k['run']} cases, so the tests can detect the attacks. All tasks and candidates are fixtures.

```bash
sudo python3 -B -m tests.independent_eval.run_suite
```

## The twelve required attacks

| Attack | Scenario | Status | Checks | Disclosed gap |
|---|---|---|---|---|"""]
out += [f"| {n} | {i} | {S[i]['status']} | {S[i]['actual'].split()[0]} | {S[i]['known_gaps'] or '—'} |" for n, i in REQUIRED]
out += ["\n## All scenarios\n\n| ID | Attack | Status |\n|---|---|---|"]
out += [f"| {i} | {s['objective']} | {s['status']} |" for i, s in S.items()]
out += [f"\nEvery expected and actual value is in `ADVERSARIAL_TEST_MATRIX.json`. Python {m['python']}, kernel {m['kernel']}.",
        "\n## Failures found while building this\n\n- The custodian crashed when asked to score a session in which no run had been committed (A11). Fixed.",
        "- A26 and A27 first failed because the test treated a scorer's refusal as an error. The test was corrected; the refusal is the intended result.",
        "- The A27 control was unreliable in commit `d9f1ce6`. That commit reported 27 of 27, but on 2026-12-23 A27 failed in 6 of 12 repeat runs, and two runs of the whole suite gave 26 of 27. The defence held every time. With it removed, another rule sometimes caught the same attack, depending on random draws. The attack now uses a candidate that always observes the arm it picks, so only the removed defence can catch it. The scorers were not changed."]
(D / "EVALUATOR_ADVERSARIAL_TEST_RESULTS.md").write_text("\n".join(out) + "\n")
