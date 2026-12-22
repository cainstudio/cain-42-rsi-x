"""Workflow-approval manifest validator for the audit kit (one of three independent implementations; the others are
experiments/stage_18/verify18.py and experiments/stage_18/workflow_approval/protected_refs_check_v2.py).
Reads git objects only through ia_git.GitStore (every object re-hashed). Standard library only."""
import hashlib, json

SCHEMA = "cain42.workflow_approvals.v1"


def _canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def _workflows(store, commit):
    """{path: blob} for every file directly under .github/workflows at commit (own tree parser)."""
    r = store.resolve(commit, ".github/workflows")
    if r is None:
        return {}
    return {f".github/workflows/{n}": oid for n, (mode, oid) in store.tree(r[1]).items() if not mode.startswith("40")}


def validate(store, main, manifest_text, history_texts, anchor_blob):
    """Return (ok, problems, active) for the manifest against the main commit in store."""
    P = []
    try:
        m = json.loads(manifest_text)
    except (ValueError, TypeError) as e:
        return False, [f"manifest missing or malformed: {e}"], {}
    if not isinstance(m, dict) or m.get("schema") != SCHEMA or not isinstance(m.get("approvals"), list) or not m["approvals"]:
        return False, ["manifest schema invalid or no approvals"], {}
    ents = m["approvals"]
    prev = None
    for i, e in enumerate(ents, 1):
        tag = f"entry {i}"
        if e.get("version") != i:
            P.append(f"{tag}: version {e.get('version')} (versions must be 1..n, no gaps or repeats)")
        body = {k: v for k, v in e.items() if k != "entry_sha256"}
        if hashlib.sha256(_canon(body)).hexdigest() != e.get("entry_sha256"):
            P.append(f"{tag}: entry_sha256 does not match its content")
        if e.get("previous_entry_sha256") != (prev["entry_sha256"] if prev else None):
            P.append(f"{tag}: previous_entry_sha256 does not link to the previous entry")
        if e.get("status") not in ("APPROVED", "REVOKED"):
            P.append(f"{tag}: status must be APPROVED or REVOKED")
        prov = e.get("provenance") or {}
        if prov.get("independent_approval") is not False or prov.get("signature") is not None:
            P.append(f"{tag}: claims independent approval or a signature, but no independent key exists")
        if e.get("status") == "APPROVED":
            try:
                ok_anc = store.is_ancestor(e["approval_commit"], main)
            except Exception:
                ok_anc = False
            if not ok_anc:
                P.append(f"{tag}: approval_commit is not an ancestor of main")
            else:
                r = store.resolve(e["approval_commit"], e.get("path", ""))
                if r is None or r[1] != e.get("git_blob"):
                    P.append(f"{tag}: approval_commit does not contain path at git_blob")
                elif hashlib.sha256(store.raw(r[1])[1]).hexdigest() != e.get("sha256"):
                    P.append(f"{tag}: sha256 does not match the approved blob")
        prev = e
    if ents[0].get("git_blob") != anchor_blob:
        P.append("entry 1 does not equal the genesis anchor (Stage 17 published pin)")
    for j, h in enumerate(history_texts):
        try:
            old = json.loads(h)["approvals"]
        except (ValueError, KeyError, TypeError):
            P.append(f"history version {j + 1} unreadable"); continue
        if ents[:len(old)] != old:
            P.append(f"history version {j + 1} is not a prefix of the current manifest (history was edited)")
    active = {}
    for e in ents:
        active[e.get("path")] = e
    wf = _workflows(store, main)
    base = m.get("baseline_workflows", {})
    base_wf = _workflows(store, base.get("commit", "")) if base.get("commit") else {}
    for p, oid in sorted(wf.items()):
        if p in active:
            e = active[p]
            if e.get("status") != "APPROVED" or oid != e.get("git_blob"):
                P.append(f"main:{p} blob {oid[:12]} is not the active approved content")
        elif p in base.get("paths", []) and base_wf.get(p) == oid:
            pass
        else:
            P.append(f"main:{p} is not approved (unexpected or changed workflow)")
    for p, e in active.items():
        if e.get("status") == "APPROVED" and p not in wf:
            P.append(f"main:{p} is approved but absent")
    return not P, P, {p: {"version": e.get("version"), "status": e.get("status"), "git_blob": e.get("git_blob")} for p, e in active.items()}
