#!/usr/bin/env python3
"""Render ADVERSARIAL_TEST_RESULTS.md from ADVERSARIAL_TEST_MATRIX.json."""
import json
from pathlib import Path

D = Path(__file__).resolve().parent
m = json.loads((D / "ADVERSARIAL_TEST_MATRIX.json").read_text())
c, k = m["counts"], m["controls"]
out = [f"""# Adversarial test results

**{c['PASS']} PASS, {c['PARTIAL']} PARTIAL, {c['FAIL']} FAIL, {c['BLOCKED']} BLOCKED, {c['NOT RUN']} NOT RUN. {m['checks']} checks in {len(m['scenarios'])} scenarios.**

Every scenario starts real services under separate uids and attacks them through sockets, files or candidate code. PARTIAL means every check passed but a gap in coverage is disclosed.

**Controls:** {k['effective']} of {k['run']} defence-removal controls worked. Each control removes one defence and re-runs the scenario, which must then fail. A19 has none because it compares against the legacy evaluator.

Some scenarios patch the staged evaluator to act as a dishonest or faulty role, and the harness uses root to edit files at rest. Tasks and candidates are fixtures; no scientific result can be drawn from them.

Rerun: `sudo python3 -B -m tests.independent_eval.run_suite`. Every expected and actual value is in `ADVERSARIAL_TEST_MATRIX.json`. Python {m['python']}, kernel {m['kernel']}.
"""]
for s in m["scenarios"]:
    ctl = s["defence_removal_controls"]
    out.append(f"""## {s['id']} {s['objective']}: {s['status']}

- **Entry point:** {s['entry_point']}
- **Expected:** {s['expected']}
- **Actual:** {s['actual']}; controls {sum(x['attack_then_detected_by_test'] for x in ctl)}/{len(ctl)}
""" + (f"- **Gap:** {s['known_gaps']}\n" if s["known_gaps"] else "") +
               f"- **Evidence:** `ADVERSARIAL_TEST_MATRIX.json`, entry {s['id']}\n- **Command:** `{s['verification_command']}`\n")
(D / "ADVERSARIAL_TEST_RESULTS.md").write_text("\n".join(out))
