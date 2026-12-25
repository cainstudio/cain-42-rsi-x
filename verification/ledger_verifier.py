#!/usr/bin/env python3
"""Check a ledger export offline. Imports no RSI-X code except the standalone receipt verifier next to it.

It finds: a broken or shortened event history, changed records, approvals used twice or for something else,
receipts that do not match their approval or their worker runs, and adoptions without a completed, verified gain.

It cannot find: a ledger rewritten as a whole by someone who can write the file (compare the printed `head` with a
copy kept elsewhere), a removed end of the history without that copy, or a wrong claim made by the program that wrote
the receipts. In a local-dev ledger the program approved itself.
"""
import argparse, gzip, hashlib, json, math, random, statistics, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from receipt_verifier import verify_receipt

TABLES = ("meta", "authorizations", "executions", "receipts", "adoptions", "incumbents", "events")


def sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def without(value, *names):
    return {k: v for k, v in value.items() if k not in names}


def signed(public_key, auth):
    """The approver's Ed25519 signature, checked with the openssl program."""
    with tempfile.TemporaryDirectory() as tmp:
        key, message, signature = (Path(tmp) / n for n in ("key", "message", "signature"))
        key.write_text(public_key); message.write_text(auth["authorization_hash"])
        signature.write_bytes(bytes.fromhex(auth.get("signature") or ""))
        return subprocess.run(["openssl", "pkeyutl", "-verify", "-pubin", "-inkey", str(key), "-rawin", "-in", str(message),
                               "-sigfile", str(signature)], capture_output=True, timeout=10).returncode == 0


def check_program_receipt(r, scope, where, say):
    """The receipt matches the approval, and its rows match the attested worker runs."""
    pairs = {"candidate_id": r["candidate"]["id"], "candidate_code_sha256": r["candidate"]["code_sha256"],
             "task_spec_sha256": r["task"]["task_spec_sha256"], "policy_sha256": r["policy"]["sha256"],
             "commit": r["evaluator_commit"], "generation": r["generation"], "parent_generation": r["parent_generation"]}
    for key, value in pairs.items():
        if scope[key] != value:
            say(f"{where}: receipt does not match approval: {key}")
    if r["rejection_reason"]:
        return
    rows = []
    for run in r["execution"]["attested_runs"]:
        attested = run["receipt"]
        if attested["receipt_hash"] != sha(without(attested, "receipt_hash", "signature")):
            say(f"{where}: worker receipt changed")
        if attested["result"]["rows_sha256"] != sha(run["rows"]):
            say(f"{where}: worker rows changed")
        if attested["candidate"]["code_sha256"] != r["candidate"]["code_sha256"]:
            say(f"{where}: worker ran other code")
        run_evidence = attested["execution"]
        if (run_evidence["evaluator_commit"], attested["generation"]) != (r["evaluator_commit"], f"G{r['generation']}" if r["generation"] is not None else None):
            say(f"{where}: worker run of another commit or generation")
        if run_evidence["profile"]["controls_failed"] or set(run_evidence["profile"]["controls_required"]) != set(run_evidence["profile"]["controls_established"]):
            say(f"{where}: worker controls incomplete")
        rows += [{k: row[k] for k in ("uid", "domain", "quality")} for row in run["rows"]]
    if rows != r["result"]["rows"] or not math.isclose(sum(x["quality"] for x in rows) / max(1, len(rows)),
                                                       r["result"]["mean_quality"], abs_tol=1e-12):
        say(f"{where}: result differs from worker rows")


GATES = {"paired_gate.v1": (20, 0.10, None), "paired_gate.v2": (240, 0.05, "paired.v1"), "paired_gate.v3": (150, 0.05, "paired.v1"), "paired_gate.v4": (60, 0.01, "paired.v1")}  # tasks per domain, allowed domain loss, pairing
FAMILIES = {"REPAIR": (24, 0.25), "MATH": (32, 0.35), "CAUSAL": (20, 0.30)}  # arms, noise


def exam_spec(seed):
    """The tasks of an exam, generated again from its seed. Written separately from the program's own generator."""
    tasks = []
    for domain, (n, noise) in FAMILIES.items():
        for i in range(240):
            r = random.Random(int.from_bytes(hashlib.sha256(f"task|{domain}|{seed}|exam|{i}".encode()).digest()[:8], "big"))
            q = [r.random() * 0.3 for _ in range(n)]
            best = r.randrange(n)
            q[best] = 0.85 + r.random() * 0.15
            for j in r.sample(range(n), k=max(2, n // 6)):
                q[j] = max(q[j], 0.45 + r.random() * 0.25)
            tasks.append({"uid": hashlib.sha256(f"{domain}|{seed}|exam|{i}".encode()).hexdigest()[:16], "domain": domain,
                          "n": n, "qualities": q, "noise": noise, "budget": 32})
    uids = [t["uid"] for t in tasks]
    return uids, sha({"pairing": "paired.v1", "n_tasks": len(tasks), "seeds": [0], "task_uids_sha256": sha(uids), "purpose": "holdout",
                      "task_contents_sha256": sha(tasks), "task_domains": sorted(FAMILIES)})


def item_exam_spec(seed):
    """The Stage 20.33 exam from its seed, again written separately, with other methods for the exact optimum."""
    stream = lambda *parts: random.Random(int.from_bytes(hashlib.sha256("|".join(map(str, parts)).encode()).digest()[:8], "big"))
    tasks = []
    for domain in ("PACK", "JOBS", "LINK"):
        for i in range(150):
            name, r = f"{seed}/{i}", stream("variant", domain, f"{seed}/{i}")
            u, tight, tight_b, corr, density = r.uniform, 1, 1, 0.0, 0
            if domain == "LINK":
                n, spread, density = r.randint(16, 19), u(.15, .7), u(.25, .5)
            elif domain == "PACK":
                n, tight, tight_b, corr, spread = r.randint(14, 17), u(.15, .4), u(.15, .4), u(-.5, .8), u(.3, .8)
            else:
                n, tight, corr, spread = r.randint(14, 18), u(.25, .55), u(-.6, .8), u(.3, .9)
            r = stream("item-task", domain, name, "exam", i)
            a, b = [r.randint(2, 20) for _ in range(n)], [r.randint(2, 20) for _ in range(n)]
            v = [round(math.exp(spread * (corr * (x - 11) / 6 + math.sqrt(1 - corr ** 2) * r.gauss(0, 1) * .8)) * 10, 3) for x in a]
            t = {"uid": hashlib.sha256(f"{domain}|{name}|exam|{i}".encode()).hexdigest()[:16], "domain": domain, "values": v, "cost_a": a,
                 "cost_b": b, "due": [10 ** 6] * n, "links": [], "limit_a": 10 ** 6, "limit_b": 10 ** 6}
            if domain == "PACK":
                t["limit_a"], t["limit_b"] = int(tight * sum(a)), int(tight_b * sum(b))
                states = {(0, 0): 0.0}  # keep only states that no other state beats in both costs and value
                for k in range(n):
                    for (x, y), value in list(states.items()):
                        key = (x + a[k], y + b[k])
                        if key[0] <= t["limit_a"] and key[1] <= t["limit_b"]:
                            states[key] = max(states.get(key, 0.0), value + v[k])
                top = max(states.values())
            elif domain == "JOBS":
                horizon = tight * sum(a) * 1.6
                t["due"] = [max(c, int(r.uniform(.2, 1.0) * horizon)) for c in a]
                order, memo = sorted(range(n), key=lambda k: t["due"][k]), {}
                def jobs(k, clock):
                    if k == n:
                        return 0.0
                    if (k, clock) not in memo:
                        j, end = order[k], clock + a[order[k]]
                        memo[k, clock] = max(jobs(k + 1, clock), v[j] + jobs(k + 1, end) if end <= t["due"][j] else 0.0)
                    return memo[k, clock]
                top = jobs(0, 0)
            else:
                t["links"] = [[x, y] for x in range(n) for y in range(x) if r.random() < density]
                near, memo = [1 << k for k in range(n)], {0: 0.0}
                for x, y in t["links"]:
                    near[x] |= 1 << y; near[y] |= 1 << x
                def free(left):
                    if left not in memo:
                        k = left.bit_length() - 1
                        memo[left] = max(v[k] + free(left & ~near[k]), free(left & ~(1 << k)))
                    return memo[left]
                top = free((1 << n) - 1)
            tasks.append({**t, "optimum": round(top, 6)})
    return tasks


def search_exam_spec(seed):
    """The exam for search policies: 60 variants per family, each a whole search. Its scores are repeated by replay_meta.py."""
    names = [(f, f"{seed}/exam/{i}") for f in ("PACK", "JOBS", "LINK") for i in range(60)]
    return [{"uid": hashlib.sha256(f"search|{f}|{n}|exam".encode()).hexdigest()[:16], "domain": f, "name": n, "split": "exam"} for f, n in names]


def item_spec_hash(tasks):
    return sha({"pairing": "paired.v1", "n_tasks": len(tasks), "seeds": [0], "task_uids_sha256": sha([t["uid"] for t in tasks]),
                "purpose": "holdout", "task_contents_sha256": sha(tasks), "task_domains": ["JOBS", "LINK", "PACK"]})


def witness_entry_ok(public_key, entry):
    body = json.dumps(without(entry, "signature"), sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()
    with tempfile.TemporaryDirectory() as tmp:
        key, message, signature = (Path(tmp) / n for n in ("key", "message", "signature"))
        key.write_text(public_key); message.write_bytes(body); signature.write_bytes(bytes.fromhex(entry["signature"]))
        return subprocess.run(["openssl", "pkeyutl", "-verify", "-pubin", "-inkey", str(key), "-rawin", "-in", str(message),
                               "-sigfile", str(signature)], capture_output=True, timeout=10).returncode == 0


def gate_problem(rule, new, old, attempt=1):
    """The paired gate, written again here so that it is checked without the program's own code."""
    size, loss, pairing = GATES[rule]
    a, b = new["result"]["rows"], old["result"]["rows"]
    if [x["uid"] for x in a] != [x["uid"] for x in b] or len({x["uid"] for x in a}) != len(a):
        return "tasks are not paired"
    if new["task"].get("pairing") != pairing or old["task"].get("pairing") != pairing:
        return "wrong pairing"
    by_domain = {}
    for x, y in zip(a, b):
        by_domain.setdefault(x["domain"], []).append(x["quality"] - y["quality"])
    if set(by_domain) != ({"PACK", "JOBS", "LINK"} if rule in ("paired_gate.v3", "paired_gate.v4") else set(FAMILIES)) or any(len(v) != size for v in by_domain.values()):
        return "wrong number of tasks"
    every = [d for v in by_domain.values() for d in v]
    mean = sum(every) / len(every)
    error = math.sqrt(sum((d - mean) ** 2 for d in every) / (len(every) - 1) / len(every))
    z = 1.645 if rule == "paired_gate.v1" else statistics.NormalDist().inv_cdf(1 - 0.05 / (attempt * (attempt + 1)))
    if not mean - z * error > 0:
        return "gain is not distinguishable from noise"
    if min(sum(v) / len(v) for v in by_domain.values()) < -loss:
        return "too large a loss in one domain"


def verify(export, expected_head=None):
    errors = []
    say = errors.append
    try:
        if export.get("schema") != "rsix.ledger_export.v1" or set(export) != {"schema", *TABLES}:
            return {"ok": False, "errors": ["bad_export"]}
        prev, events = "0" * 64, []
        for number, row in enumerate(export["events"], 1):
            body = json.loads(row["body_json"])
            if (row["seq"], body["seq"], row["prev"]) != (number, number, prev):
                say(f"event {number}: missing or out of order")
            if hashlib.sha256((row["prev"] + row["body_json"]).encode()).hexdigest() != row["hash"]:
                say(f"event {number}: changed")
            prev = row["hash"]; events.append(body)
        if expected_head and prev != expected_head:
            say("history does not end at the expected head")
        of = lambda kind: [e for e in events if e["event"] == kind]
        meta = {m["key"]: m["value"] for m in export["meta"]}
        created = of("CREATE")
        key_hash = hashlib.sha256(meta.get("approver_public_key", "").encode()).hexdigest()
        if len(created) != 1 or created[0]["mode"] != meta.get("mode") or not meta.get("ledger_id") or created[0]["ledger_id"] != meta["ledger_id"] or created[0]["mechanism_rule"] != meta.get("mechanism_rule") or created[0]["approver_key_sha256"] != key_hash or created[0].get("witness_key_sha256") != (
                hashlib.sha256(meta["witness_public_key"].encode()).hexdigest() if "witness_public_key" in meta else None):
            say("ledger id, mode, rule, approver key or witness key changed")

        auths = {}
        for row in export["authorizations"]:
            a = json.loads(row["auth_json"]); auths[row["authorization_id"]] = (row, a)
            if sha(without(a, "authorization_hash", "signature")) != a["authorization_hash"] or a["authorization_hash"] != row["auth_hash"]:
                say(f"approval {row['authorization_id']}: changed")
            if a["scope"].get("ledger_id", meta["ledger_id"] if meta["mode"] == "local-dev" else None) != meta["ledger_id"]:
                say(f"approval {row['authorization_id']}: made for another ledger")
            if meta["mode"] == "production" and not signed(meta["approver_public_key"], a):
                say(f"approval {row['authorization_id']}: not signed by the approver")
            used = [e for e in events if e["event"] in ("START", "ADOPT", "GENESIS", "REVOKE", "EXAM") and e["authorization"] == row["auth_hash"]]
            want = {"START": "CONSUMED", "ADOPT": "CONSUMED", "GENESIS": "CONSUMED", "EXAM": "CONSUMED", "REVOKE": "REVOKED"}[used[0]["event"]] if used else "ISSUED"
            if len(used) > 1:
                say(f"approval {row['authorization_id']}: used more than once")
            if row["status"] != want:
                say(f"approval {row['authorization_id']}: status {row['status']}, history says {want}")
        if sorted(e["authorization"] for e in of("REGISTER")) != sorted(r["auth_hash"] for r in export["authorizations"]):
            say("approvals differ from the history")
        if len({json.loads(r["auth_json"])["nonce"] for r in export["authorizations"]}) != len(auths):
            say("nonce used twice")

        receipts, ids = {}, set()
        for row in export["receipts"]:
            r = json.loads(row["receipt_json"]); receipts[row["receipt_hash"]] = (row, r)
            problems = [e for e in verify_receipt(r)["errors"] if e != "signature_key_required"]
            if problems or r["receipt_hash"] != row["receipt_hash"]:
                say(f"receipt {row['receipt_hash'][:12]}: {problems or 'hash mismatch'}")
            if r["receipt_id"] in ids:
                say(f"receipt {row['receipt_hash'][:12]}: duplicate id")
            ids.add(r["receipt_id"])
        if sorted(e["receipt"] for e in events if e["event"] in ("FINISH", "RECEIPT")) != sorted(receipts):
            say("receipts differ from the history")
        checked = {e["receipt"]: "VERIFIED" if e["ok"] else "REJECTED" for e in of("VERIFY")}
        if len(checked) != len(of("VERIFY")) or any(checked.get(h, "RECORDED") != row["status"] for h, (row, _) in receipts.items()):
            say("receipt states differ from the history")

        starts = {e["execution_id"]: e for e in of("START")}
        ends = {e["execution_id"]: e.get("state", "UNKNOWN") for e in events if e["event"] in ("FINISH", "UNKNOWN")}
        by_receipt = {}
        if set(starts) != {r["execution_id"] for r in export["executions"]}:
            say("executions differ from the history")
        for row in export["executions"]:
            where = f"execution {row['execution_id']}"
            _, a = auths[row["authorization_id"]]
            if a["action"] != "EXECUTE_PROGRAM_CANDIDATE" or starts.get(row["execution_id"], {}).get("authorization") != a["authorization_hash"]:
                say(f"{where}: no matching approval")
            if ends.get(row["execution_id"], "STARTED") != row["state"]:
                say(f"{where}: state differs from the history")
            if row["receipt_hash"]:
                by_receipt[row["receipt_hash"]] = row
                r = receipts[row["receipt_hash"]][1]
                if r["execution"]["authorization"] != {"execution_id": row["execution_id"], "authorization_id": row["authorization_id"]}:
                    say(f"{where}: receipt belongs to another execution")
                check_program_receipt(r, a["scope"], where, say)

        state = {e["kind"]: (0, e["config_sha256"]) for e in of("GENESIS")}
        for e in of("GENESIS"):
            a = next((a for _, a in auths.values() if a["authorization_hash"] == e["authorization"]), None)
            if not a or a["action"] != "SET_FIRST_CONFIGURATION" or a["scope"]["candidate_code_sha256"] != e["config_sha256"]:
                say(f"first {e['kind']} configuration has no matching approval")
        adoptions, used = {r["proposal_sha256"]: r for r in export["adoptions"]}, []
        proposed = [e["proposal"] for e in of("PROPOSE")]
        final_states = final = {**{d: "PENDING" for d in proposed}, **{e["proposal"]: "REJECTED" for e in of("REJECT")},
                 **{e["proposal"]: "COMMITTED" for e in of("ADOPT")}}
        ended = [e["proposal"] for e in events if e["event"] in ("ADOPT", "REJECT")]
        if len(proposed) != len(set(proposed)) or len(ended) != len(set(ended)) or final != {d: r["state"] for d, r in adoptions.items()}:
            say("adoption states differ from the history")
        done = {"PROPOSE": set(), "VERIFY": set(), "FINISH": set(), "START": set()}
        for e in events:  # each step only after the step it depends on
            if e["event"] == "FINISH" and e["execution_id"] not in done["START"]:
                say(f"event {e['seq']}: receipt before its execution")
            if e["event"] == "PROPOSE":
                p = json.loads(adoptions[e["proposal"]]["proposal_json"])
                if not {p[n] for n in ("candidate_receipt", "parent_receipt") if p[n]} <= done["VERIFY"]:
                    say(f"event {e['seq']}: proposed before its receipts were verified")
            if e["event"] in ("ADOPT", "REJECT") and e["proposal"] not in done["PROPOSE"]:
                say(f"event {e['seq']}: decided before it was proposed")
            if e["event"] in done:
                done[e["event"]].add(e.get("execution_id") or e.get("proposal") or (e.get("receipt") if e.get("ok") else None))
        exams, versions = {}, {0: next((e["config_sha256"] for e in of("GENESIS") if e["kind"] == "MECHANISM"), None)}
        for e in events:
            if e["event"] == "ADOPT" and e["kind"] == "MECHANISM":
                versions[e["version"]] = e["config_sha256"]
            if e["event"] != "EXAM":
                continue
            where, key = f"exam at event {e['seq']}", (e["parent_version"], e["candidate_sha256"])
            a = next((a for _, a in auths.values() if a["authorization_hash"] == e["authorization"]), None)
            if not a or a["action"] != "OPEN_EXAM" or a["scope"]["candidate_code_sha256"] != e["candidate_sha256"]:
                say(f"{where}: no matching approval")
            else:
                draw = hashlib.sha256((a["authorization_hash"] + a["signature"]).encode()).hexdigest() if meta["mode"] == "production" else e.get("local_draw")
                if "witness_public_key" in meta:
                    t = e.get("ticket") or {}
                    if not t or not witness_entry_ok(meta["witness_public_key"], t) or t["kind"] != "exam" or any(t[k] != v for k, v in {
                            "ledger_id": meta["ledger_id"], "candidate_sha256": e["candidate_sha256"], "parent_sha256": e["parent_sha256"],
                            "parent_version": e["parent_version"], "approval_sha256": e["authorization"], "attempt": e["attempt"],
                            "head": export["events"][e["seq"] - 1]["prev"]}.items()):
                        say(f"{where}: no valid ticket of the witness")
                    elif e["seed"] != hashlib.sha256((draw + t["draw"]).encode()).hexdigest():
                        say(f"{where}: seed does not follow from approval and witness")
                elif meta["mode"] == "production" and e["seed"] != draw:
                    say(f"{where}: seed does not follow from the approver's signature")
            if e["parent_version"] != max(versions) or e["parent_sha256"] != versions[max(versions)]:
                say(f"{where}: wrong parent")
            counted = 1 + sum(v == e["parent_version"] for v, _ in exams)  # the witness may know of exams that are missing here
            if key in exams or (e["attempt"] < counted if "witness_public_key" in meta else e["attempt"] != counted):
                say(f"{where}: attempts not counted correctly")
            exams[key] = e
        for e in of("ADOPT"):
            where, row = f"adoption {e['proposal'][:12]}", adoptions.get(e["proposal"])
            if not row:
                continue
            p, (_, a) = json.loads(row["proposal_json"]), auths[row["authorization_id"]]
            if "witness_public_key" in meta:
                w = e.get("witness") or {}
                if not w or not witness_entry_ok(meta["witness_public_key"], w) or (w["kind"], w["ledger_id"], w["proposal_sha256"], w["parent_version"], w["head"]) != (
                        "adoption", meta["ledger_id"], e["proposal"], p["parent_version"], export["events"][e["seq"] - 1]["prev"]):
                    say(f"{where}: no valid certificate of the witness")
            s = a["scope"]
            if sha(p) != row["proposal_sha256"] or sha(p["candidate"]) != p["candidate_sha256"]:
                say(f"{where}: proposal changed")
            if any(row[k] != p[k] for k in ("kind", "candidate_sha256", "parent_sha256", "candidate_receipt", "parent_receipt")):
                say(f"{where}: record does not match its proposal")
            if a["action"] != "ADOPT_CANDIDATE" or s.get("proposal_sha256") != row["proposal_sha256"] or e["authorization"] != a["authorization_hash"]:
                say(f"{where}: no matching approval")
            version, current = state[p["kind"]]
            if (p["parent_sha256"], p["parent_version"]) != (current, version) or e["version"] != version + 1 or row["version"] != e["version"]:
                say(f"{where}: wrong parent or version")
            state[p["kind"]] = (e["version"], p["candidate_sha256"])
            if p["kind"] == "SEARCH_MEMORY":
                continue
            if p["rule"] != (meta["mechanism_rule"] if p["kind"] == "MECHANISM" else "mean_gain.v1"):
                say(f"{where}: rule not allowed by this ledger")
            pair = []
            for name in ("candidate_receipt", "parent_receipt"):
                rrow, r = receipts[p[name]]; pair.append(r); used.append(p[name])
                if rrow["used_by"] != row["proposal_sha256"]:
                    say(f"{where}: {name} not marked as used by it")
                if r["task"]["task_spec_sha256"] != p["task_spec_sha256"] or r["generation"] != p["generation"] or r["policy"]["sha256"] != p["policy_sha256"]:
                    say(f"{where}: {name} is about something else")
                if r["candidate"]["kind"] == "program" and by_receipt.get(p[name], {}).get("state") != "COMPLETED":
                    say(f"{where}: {name} has no completed execution")
                if r["task"].get("purpose") != "holdout":
                    say(f"{where}: {name} is not holdout evidence")
                if r["rejection_reason"]:
                    say(f"{where}: {name} reports a failure")
            body = without(p["candidate"], "code") if p["candidate"].get("kind") == "program" else p["candidate"]
            if pair[0]["candidate"]["mechanism_sha256"] != sha(body):
                say(f"{where}: candidate_receipt is about another candidate")
            if not pair[0]["result"]["mean_quality"] > pair[1]["result"]["mean_quality"]:
                say(f"{where}: receipts show no gain")
            exam = exams.get((p["parent_version"], p["candidate_sha256"]))
            if p["rule"] in ("paired_gate.v2", "paired_gate.v3", "paired_gate.v4"):
                uids, spec = (None, None) if not exam else exam_spec(exam["seed"]) if p["rule"] == "paired_gate.v2" else (
                    lambda tasks: ([t["uid"] for t in tasks], item_spec_hash(tasks)))((search_exam_spec if p["rule"] == "paired_gate.v4" else item_exam_spec)(exam["seed"]))
                if not exam or p["task_spec_sha256"] != spec or any([x["uid"] for x in r["result"]["rows"]] != uids for r in pair):
                    say(f"{where}: its tasks are not the exam drawn for it")
            if p["rule"] in GATES and (problem := gate_problem(p["rule"], *pair, exam["attempt"] if exam else 1)):
                say(f"{where}: {problem}")
        if len(used) != len(set(used)):
            say("a receipt supports two adoptions")
        final = {r["kind"]: (r["version"], r["config_sha256"]) for r in export["incumbents"]}
        if final != state or any(sha(json.loads(r["config_json"])) != r["config_sha256"] for r in export["incumbents"]):
            say("current configuration does not follow from the adoptions")
        states = [r["state"] for r in export["executions"]]
        return {"ok": not errors, "errors": errors, "mode": meta.get("mode"), "ledger_id": meta["ledger_id"], "head": prev, "events": len(events),
                "executions": {s: states.count(s) for s in sorted(set(states))}, "receipts": len(receipts),
                "adoptions": {s: list(final_states.values()).count(s) for s in sorted(set(final_states.values()))}, "independent_approval": False,
                "not_checked": ["whole-file replacement or an older copy put back, without an external head", "who holds the approver key",
                                *(["who runs the witness"] if "witness_public_key" in meta else []),
                                "scientific meaning of the scores"]}
    except (KeyError, TypeError, ValueError, AttributeError, IndexError, ArithmeticError, OSError, subprocess.SubprocessError) as exc:
        return {"ok": False, "errors": [*errors, f"malformed:{type(exc).__name__}:{exc}"]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export", type=Path)
    ap.add_argument("--expected-head")
    args = ap.parse_args()
    raw = gzip.decompress(args.export.read_bytes()) if args.export.suffix == ".gz" else args.export.read_bytes()
    report = verify(json.loads(raw), args.expected_head)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["ok"] else 1)
