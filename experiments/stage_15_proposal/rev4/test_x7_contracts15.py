"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev4: contract tests for the not-yet-implemented Stage 15 components (blocker X7), written before any
implementation. For each component the test:
  * fail-safe check (must PASS now): calling the stub raises NotImplementedComponent, so integration stops safely;
  * contract check: exercises the documented invariants. While the component is a stub this is recorded as
    NOT IMPLEMENTED. It is never recorded as PASS until a real implementation satisfies it.
Run: python3 -I -B test_x7_contracts15.py   (exit 0 when every fail-safe check passes; contract checks are expected
to be NOT IMPLEMENTED at rev4)"""
import json, os, random, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import x7_contracts15 as X

THETA = {"op": {"point": [3.0, 1.0], "grow": [1.0, 2.0], "hoist": [2.0, 2.0]}}


def contract(name):
    """Contract checks, written against the docstrings. Each returns True only when a real implementation behaves."""
    r = random.Random(7)
    if name == "theta_alpha":
        z = X.theta_alpha(THETA, 0.0); o = X.theta_alpha(THETA, 1.0)
        return all(v == [1.0, 1.0] for v in z["op"].values()) and o == THETA
    if name == "derange_theta":
        d = X.derange_theta(THETA, r)
        return sorted(map(tuple, d["op"].values())) == sorted(map(tuple, THETA["op"].values())) and all(d["op"][k] != THETA["op"][k] for k in THETA["op"])
    if name == "fill_rule":
        return X.fill_rule(1648, 1500) == 148
    if name == "overlap_near_duplicate":
        e = ("f", "m")
        return X.overlap_near_duplicate(e, e, {}) is True
    # remaining components need fixtures that only exist once the harness exists; calling them is the check
    getattr(X, name)(*([None] * {"factor_a_proposals": 2, "factor_b_dedup": 3, "factor_c_gate": 2, "build_libraries": 2,
                                  "transplant": 2, "yoked_replay": 2, "sealed_evaluation_adapter": 3, "analyse_part": 2}[name]))
    return False


rows = []
for name in X.COMPONENTS:
    fn = getattr(X, name)
    try:
        fn(*([None] * (fn.__code__.co_argcount - len(fn.__defaults__ or ()))))
        failsafe = False
    except X.NotImplementedComponent:
        failsafe = True
    except Exception:
        failsafe = False
    try:
        c = "PASS" if contract(name) else "FAIL"
    except X.NotImplementedComponent:
        c = "NOT IMPLEMENTED"
    rows.append({"component": name, "fail_safe_stop": "PASS" if failsafe else "FAIL", "contract": c})

out = {"marking": "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED",
       "n_components": len(rows),
       "fail_safe_pass": sum(r["fail_safe_stop"] == "PASS" for r in rows),
       "contracts_implemented_and_passing": sum(r["contract"] == "PASS" for r in rows),
       "contracts_not_implemented": sum(r["contract"] == "NOT IMPLEMENTED" for r in rows),
       "components": rows,
       "status": "X7 OPEN: contracts and tests exist; no component is implemented."}
print(json.dumps(out, indent=1, ensure_ascii=False))
sys.exit(0 if out["fail_safe_pass"] == out["n_components"] else 1)
