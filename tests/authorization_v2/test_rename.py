"""The rename test must see the problem it is made for, and must not be passable by a trick."""
import json, sys
import pytest
from .conftest import ROOT, ok, sh

EVAL = "improver/evaluation_engine/evaluator.py"; NAMED = '_rng(NEUTRAL, "eval", task.uid, seed) if naming'
TRICKS = {"mechanism name back in the seed": (EVAL, NAMED, '_rng(NEUTRAL, "eval", task.uid, seed, mechanism.get("id", "")) if naming'), "policy name back in the seed": (EVAL, '_rng(NEUTRAL, "policy", salt) if naming', '_rng(NEUTRAL, "policy", salt, NAME[0]) if naming'),
          "order of fields matters again": (EVAL, "for o in OPERATORS if o in given}}", "for o in given if o in OPERATORS}}"), "every score is a constant": (EVAL, '"improvement": best_score - inc_score,', '"improvement": 0.0 if naming else best_score - inc_score,'),
          "scores rounded away": (EVAL, '"improvement": best_score - inc_score,', '"improvement": round(best_score - inc_score) * 1.0 if naming else best_score - inc_score,'), "tasks ignored": (EVAL, "dev_tasks = make_task_suite(salt,", "dev_tasks = make_task_suite('same' if naming else salt,"),
          "published measurement made neutral too": (EVAL, "    if naming:\n        policy = without_name(policy)", "    naming = NEUTRAL\n    if naming:\n        policy = without_name(policy)")}


def go(w): r = sh(sys.executable, "-I", "-S", "-B", w.repo / "verification/name_invariance.py", cwd=w.repo); return r, json.loads(r.stdout) if r.stdout.strip() else {}


def test_exact_zero(w, attack):
    raw = w.tmp / "raw.json"; r = sh(sys.executable, "-I", "-S", "-B", w.repo / "verification/name_invariance.py", "--raw", raw, cwd=w.repo); out = json.loads(ok(r)); rows = json.loads(raw.read_text())["rows"]; neutral = [x for x in rows if x["measurement"] != "published"]
    assert out["rename_delta"] == 0.0 and out["cases"] == out["expected_cases"] == len(neutral) == 176 and all(x["original"] == x["renamed"] for x in neutral) and out["published_measurement_policy_delta"] > .01; attack("rename", "176 renamings, compared bit for bit", "rename_delta == 0.0", out["rename_delta"])


@pytest.mark.parametrize("trick", TRICKS)
def test_tricks_fail(w, attack, trick):
    f, a, b = TRICKS[trick]; p = w.repo / f; t = p.read_text(); assert t.count(a) == 1; t = t.replace(a, b)
    if "NAME[0]" in b: t = t.replace("        policy = without_name(policy)\n", "        NAME = [policy.get('id')]; policy = without_name(policy)\n")
    p.write_text(t); r, out = go(w); assert r.returncode == 1 and out.get("ok") is False, r.stdout + r.stderr; attack("rename", trick, "check fails", {k: out[k] for k in ("rename_delta", "same_course", "different_policies_differ", "different_task_values")})


def test_fewer_cases_or_a_changed_check_run_nothing(w, attack):
    f = w.repo / "governance/rename_cases.json"; j = json.loads(f.read_text()); j["policy_names"] = ["x"]; f.write_text(json.dumps(j)); r, _ = go(w); assert r.returncode and "NoPermit" in r.stderr; attack("rename", "fewer rename cases", "refused", r.stderr); ok(sh("git", "checkout", "-q", "--", ".", cwd=w.repo))
    f = w.repo / "verification/name_invariance.py"; f.write_text(f.read_text().replace('out["ok"] = (', 'out["ok"] = True or (')); r, _ = go(w); assert r.returncode and "NoPermit" in r.stderr; attack("rename", "check changed to always pass", "refused", r.stderr); assert ok(sh(sys.executable, "-B", "scripts/update_allowed_checks.py", "--check", cwd=ROOT)) == ""
