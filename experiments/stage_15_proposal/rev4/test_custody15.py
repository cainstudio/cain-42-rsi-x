"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev4: tests of the custody mechanism (custody15.py) with a TEST-ONLY synthetic domain.
The domain is generated here from a fixed seed, has no relation to any Stage 15 evaluation domain, and is
deleted with its temporary directory. Output: JSON with one pass/fail line per test (no keys, salts or hashes,
so the output is reproducible). The OS-permission tests need root (to switch to an unprivileged UID); without
root they are recorded as NOT RUN, which counts as not verified.
Run: python3 -I -B test_custody15.py"""
import json, os, random, shutil, sys, tempfile, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import custody15 as K

results = []


def rec(name, ok, note=""):
    results.append({"test": name, "result": "PASS" if ok is True else ("NOT RUN" if ok is None else "FAIL"), **({"note": note} if note else {})})


def raises(fn, code):
    try:
        fn()
    except K.CustodyError as e:
        return e.code == code
    return False


def child_as(uid, fn):
    """Run fn in a forked child after dropping to an unprivileged uid; return its exit status (0 = fn returned True)."""
    pid = os.fork()
    if pid == 0:
        try:
            os.setgroups([]); os.setgid(uid); os.setuid(uid)
            os._exit(0 if fn() else 1)
        except BaseException:
            os._exit(2)
    _, st = os.waitpid(pid, 0)
    return os.waitstatus_to_exitcode(st)


rng = random.Random(150001)
items = ["TESTONLY item %03d | x=%.6f | label=%d" % (i, rng.random(), rng.randint(0, 1)) for i in range(40)]
canary = "CANARY-TESTONLY-%08x" % rng.getrandbits(32)
files = {"items.txt": ("\n".join(items) + "\n" + canary + "\n").encode(), "README_TESTONLY.txt": b"synthetic test domain; not a Stage 15 domain\n"}


def evaluator(sealed, program):
    rows = [ln for ln in sealed["items.txt"].decode().splitlines() if ln.startswith("TESTONLY item")]
    out = []
    for ln in rows:
        x = float(ln.split("x=")[1].split(" ")[0]); y = int(ln.split("label=")[1])
        out.append(1.0 if (x > program["threshold"]) == bool(y) else 0.0)
    return out


tmp = tempfile.mkdtemp(prefix="custody15_test_")
os.chmod(tmp, 0o755)
try:
    c_seed, c_pub = K.keypair()
    o_seed, o_pub = K.keypair()
    x_seed, x_pub = K.keypair()           # an impostor key
    cust = K.Custodian(tmp, c_seed, o_pub, evaluator)
    com = cust.seal("TESTONLY_D1", files, [canary])
    rec("seal publishes a 64-hex commitment", isinstance(com, str) and len(com) == 64)
    rec("sealing the same domain twice is refused", raises(lambda: cust.seal("TESTONLY_D1", files, [canary]), "already_sealed"))
    program = {"threshold": 0.5}
    psha = K.sha(K.canon(program))
    later = time.time() + 3600
    good = K.operator_authorization(o_seed, action="evaluate", domain_id="TESTONLY_D1", request_id="r1", expires=later, program_sha256=psha, query_budget=2)
    rec("evaluation without a signature is refused", raises(lambda: cust.evaluate("TESTONLY_D1", program, {k: v for k, v in good.items() if k != "signature"}), "bad_operator_signature"))
    forged = K.operator_authorization(x_seed, action="evaluate", domain_id="TESTONLY_D1", request_id="r2", expires=later, program_sha256=psha, query_budget=2)
    rec("authorization signed by a non-operator key is refused", raises(lambda: cust.evaluate("TESTONLY_D1", program, forged), "bad_operator_signature"))
    expired = K.operator_authorization(o_seed, action="evaluate", domain_id="TESTONLY_D1", request_id="r3", expires=time.time() - 1, program_sha256=psha, query_budget=2)
    rec("expired authorization is refused", raises(lambda: cust.evaluate("TESTONLY_D1", program, expired), "expired"))
    other = K.operator_authorization(o_seed, action="evaluate", domain_id="TESTONLY_D2", request_id="r4", expires=later, program_sha256=psha, query_budget=2)
    rec("authorization for another domain is refused", raises(lambda: cust.evaluate("TESTONLY_D1", program, other), "wrong_domain"))
    wrongact = K.operator_authorization(o_seed, action="unseal", domain_id="TESTONLY_D1", request_id="r5", expires=later)
    rec("an unseal authorization cannot be used to evaluate", raises(lambda: cust.evaluate("TESTONLY_D1", program, wrongact), "wrong_action"))
    wrongprog = K.operator_authorization(o_seed, action="evaluate", domain_id="TESTONLY_D1", request_id="r6", expires=later, program_sha256="0" * 64, query_budget=2)
    rec("evaluating a program other than the authorized one is refused", raises(lambda: cust.evaluate("TESTONLY_D1", program, wrongprog), "program_hash_mismatch"))
    res = cust.evaluate("TESTONLY_D1", program, good)
    blob = json.dumps(res)
    rec("valid evaluation returns only n, mean, sd", set(res) == {"domain_id", "n", "mean", "sd"} and res["n"] == 40)
    rec("evaluation result contains no sealed content", "TESTONLY item" not in blob and canary not in blob and "label=" not in blob)
    cust.evaluate("TESTONLY_D1", program, good)
    rec("query budget is enforced", raises(lambda: cust.evaluate("TESTONLY_D1", program, good), "query_budget_exhausted"))
    replay = K.operator_authorization(o_seed, action="unseal", domain_id="TESTONLY_D1", request_id="r1", expires=later)
    rec("a reused request id is refused (replay)", raises(lambda: cust.unseal("TESTONLY_D1", replay), "replayed_request"))
    rec("evaluating an unknown domain is refused", raises(lambda: cust.evaluate("NOPE", program, good), "unknown_domain"))
    rec("unseal without operator authorization is refused", raises(lambda: cust.unseal("TESTONLY_D1", forged), "bad_operator_signature"))
    # leak scanning
    dev = os.path.join(tmp, "dev_artifacts"); os.makedirs(dev)
    open(os.path.join(dev, "clean.txt"), "w").write("nothing sealed here\n")
    rec("leak scan on clean development artifacts raises no flag", cust.scan_for_leaks("TESTONLY_D1", [dev]) == [])
    open(os.path.join(dev, "notes.md"), "w").write("debug: saw " + canary + "\n")
    f1 = cust.scan_for_leaks("TESTONLY_D1", [dev])
    rec("leak scan detects a planted canary", any(f["kind"] == "canary" for f in f1))
    os.remove(os.path.join(dev, "notes.md"))
    open(os.path.join(dev, "copy.py"), "w").write("data = '''" + items[7] + "'''\n")
    rec("leak scan detects a copied sealed line", any(f["kind"] == "sealed_line" for f in cust.scan_for_leaks("TESTONLY_D1", [dev])))
    shutil.copy(os.path.join(cust.store, "TESTONLY_D1", "items.txt"), os.path.join(dev, "items_copy.bin"))
    rec("leak scan detects an exact copy of a sealed file", any(f["kind"] == "exact_sealed_file" for f in cust.scan_for_leaks("TESTONLY_D1", [dev])))
    # ledger integrity
    ok, _ = K.verify_ledger(cust.ledger, c_pub)
    rec("custody ledger verifies (chain and signatures)", ok)
    lines = cust.ledger.read_text().splitlines()
    rec("ledger records refusals as well as grants", sum('"refused"' in ln for ln in lines) >= 8)
    def tampered(mut):
        p = os.path.join(tmp, "ledger_copy.jsonl"); L = list(lines); mut(L); open(p, "w").write("\n".join(L) + "\n")
        return K.verify_ledger(p, c_pub)[0]
    def edit(L):
        e = json.loads(L[1]); e["domain_id"] = "EDITED"; L[1] = json.dumps(e, sort_keys=True)
    rec("editing a ledger entry is detected", tampered(edit) is False)
    rec("deleting a ledger entry is detected", tampered(lambda L: L.pop(2)) is False)
    rec("reordering ledger entries is detected", tampered(lambda L: L.__setitem__(slice(1, 3), [L[2], L[1]])) is False)
    rec("ledger verification fails under another public key", K.verify_ledger(cust.ledger, x_pub)[0] is False)
    # OS-level separation
    sealed_file = os.path.join(cust.store, "TESTONLY_D1", "items.txt")
    pub_file = os.path.join(cust.public, "TESTONLY_D1.commitment.json")
    if os.geteuid() == 0:
        DEV_UID = 61515
        def can_read(p):
            try:
                open(p, "rb").read(1); return True
            except PermissionError:
                return False
        def can_list(p):
            try:
                os.listdir(p); return True
            except PermissionError:
                return False
        def can_append(p):
            try:
                open(p, "a").write("x"); return True
            except PermissionError:
                return False
        rec("unprivileged development UID cannot read a sealed file", child_as(DEV_UID, lambda: not can_read(sealed_file)) == 0)
        rec("unprivileged development UID cannot list the sealed store", child_as(DEV_UID, lambda: not can_list(cust.store)) == 0)
        rec("unprivileged development UID cannot append to the custody ledger", child_as(DEV_UID, lambda: not can_append(cust.ledger)) == 0)
        rec("positive control: development UID can read the public commitment", child_as(DEV_UID, lambda: can_read(pub_file)) == 0)
    else:
        for n in ("unprivileged development UID cannot read a sealed file", "unprivileged development UID cannot list the sealed store",
                  "unprivileged development UID cannot append to the custody ledger", "positive control: development UID can read the public commitment"):
            rec(n, None, "needs root to switch UID")
    # unsealing and commitment check
    unseal_auth = K.operator_authorization(o_seed, action="unseal", domain_id="TESTONLY_D1", request_id="u1", expires=later)
    out = cust.unseal("TESTONLY_D1", unseal_auth)
    rec("after authorized unsealing, anyone can verify the published commitment", K.verify_unsealed(out, com))
    open(os.path.join(out, "items.txt"), "ab").write(b"tamper\n")
    rec("a modified unsealed file fails the commitment check", K.verify_unsealed(out, com) is False)
    rec("ledger still verifies after all operations", K.verify_ledger(cust.ledger, c_pub)[0])
finally:
    shutil.rmtree(tmp, ignore_errors=True)

summary = {"marking": "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED",
           "scope": "mechanism test with a TEST-ONLY synthetic domain; no Stage 15 sealed domain exists",
           "n_tests": len(results), "n_pass": sum(r["result"] == "PASS" for r in results),
           "n_not_run": sum(r["result"] == "NOT RUN" for r in results), "tests": results}
print(json.dumps(summary, indent=1, ensure_ascii=False))
sys.exit(0 if summary["n_pass"] == summary["n_tests"] else 1)
