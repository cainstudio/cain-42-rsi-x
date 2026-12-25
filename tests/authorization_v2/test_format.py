"""Random and odd inputs. The gate and the separate verifier must refuse in an orderly way, and the gate must never accept a token or write a receipt whose form the verifier rejects."""
import copy, hashlib, json, os, random, sys
import pytest
from .conftest import ROOT, verifier as V
from .test_tokens import resign
sys.path.append(str(ROOT))
from improver.governance import campaign_gate as G

ROUNDS = int(os.environ.get("RSIX_FORMAT_ROUNDS", "20000")); PEM = "a key"; KEY = hashlib.sha256(PEM.encode()).hexdigest(); H = "a" * 64
TRUST = {"repository": "o/r", "root_commit": "b" * 40, "witness_required_for": [], "revoked_authorizations": [], "witnesses": [], "approvers": [{"identity": "owner", "public_key_pem": PEM, "status": "active", "actions": list(V.RUNS)}]}
TOKEN = {"schema": V.T, "authorization_id": "auth-" + "0" * 32, "campaign_id": "probe-1", "action_type": "RUN_REHEARSAL_CAMPAIGN", "nonce": H, "single_use": True, "approver": {"identity": "owner", "key_algorithm": "ed25519", "public_key_sha256": KEY},
         "binding": {"repository": "o/r", "root_commit": "b" * 40, "commit_sha": "c" * 40, "require_clean_worktree": True, "code_manifest_sha256": H, "protocol_sha256": H, "protocol_registry_head": H, "ledger_id": "d" * 32, "expected_ledger_head": H,
                     "target": {"entrypoint": "a/b.py", "arguments": ["run", "2"]}, "compute_ceiling": {"max_task_runs": 10, "max_wall_seconds": 60}, "witness": None},
         "validity": {"issued_at_utc": 1000, "expires_at_utc": 2000, "max_clock_skew_seconds": 5}, "payload_sha256": H, "signature": {"algorithm": "ed25519", "signed_message": "x", "signature_hex": "0" * 128}}
ODD = [None, True, False, 0, -0.0, 1, 1.0, -1, 5, 6, 0.5, 2**53 - 1, 2**53, 2**63, 10**400, "1e999", "NaN", "Infinity", "", " ", "A" * 64, "a" * 63, "a" * 64 + "\n", "\ta", "probe-1 ", "PROBE-1", "pr\u043ebe-1", "o/r ", "O/R", "\u200bo/r", "../../x", "/etc/passwd", "a//b.py",
       "a/../b.py", "\0", "\ud800", "e\u0301", "\u00e9", [], {}, [[]], {"": ""}, "x" * 100000, 86400, 86401, 604801, "RUN_DEV_CAMPAIGN", "ADOPT_CANDIDATE"]


def places(x, at=()):
    yield at
    for k, v in (x.items() if isinstance(x, dict) else enumerate(x) if isinstance(x, list) else ()): yield from places(v, (*at, k))


def disturb(x, r):
    """One to three random changes: another value, a missing, doubled or renamed field."""
    x = copy.deepcopy(x)
    for _ in range(r.choice((1, 1, 2, 3))):
        *way, last = r.choice([p for p in places(x) if p]); at = x
        for k in way: at = at[k]
        how = r.random()
        if how < .7: at[last] = copy.deepcopy(r.choice(ODD))
        elif how < .8 and isinstance(at, dict): del at[last]
        elif how < .9 and isinstance(at, dict): at[r.choice((last.upper(), last + " ", "extra"))] = at[last]
        else: at[last] = copy.deepcopy(r.choice([1, "a", {}]))
    return x


def text(x, r):
    """As JSON, now and then with numbers that JSON does not know, a doubled name or a cut."""
    t = json.dumps(x); t = t.replace('"1e999"', "1e999").replace('"NaN"', "NaN").replace('"Infinity"', "-Infinity"); how = r.random()
    if how < .03: t = t[:r.randrange(len(t))]
    elif how < .06: t = t.replace('"schema":', '"schema": "x", "schema":', 1)
    elif how < .08: t = "\ufeff" + t
    return t.encode()


def says(function, refusal):
    try: function()
    except refusal as why: return str(why) or "refused"
    return None


def rounds(good, gate, check, tmp_path):
    r = random.Random(20361); f = tmp_path / "x.json"; count = {"refused by both": 0, "accepted by both": 0, "refused by the gate only": 0}
    for i in range(ROUNDS):
        x = disturb(good, r)
        if r.random() < .8:                                                        # most of them with correct hashes, or every one would stop there
            try: x = good_hashes(x)
            except (ValueError, TypeError, KeyError, UnicodeError, AttributeError): pass
        raw = text(x, r); f.write_bytes(raw); a = says(lambda: gate(G.read(raw)), G.NoPermit)
        try: b = says(lambda: check(V.load(f)), V.Bad)
        except (KeyError, TypeError, ValueError, AttributeError, IndexError, RecursionError) as exc: b = f"malformed:{type(exc).__name__}"      # main() reports these as FAIL
        assert a or not b, f"round {i}: the gate accepts what the verifier rejects ({b}): {raw[:3000]}"
        count["accepted by both" if not a else "refused by both" if b else "refused by the gate only"] += 1
    assert min(count["refused by both"], count["accepted by both"]) > ROUNDS // 200, count; return count


def good_hashes(x):
    if "receipt_hash" in x: return {**x, "receipt_hash": G.digest({k: v for k, v in x.items() if k != "receipt_hash"})}
    sha = G.digest({k: v for k, v in x.items() if k not in ("payload_sha256", "signature")}); return {**x, "payload_sha256": sha, "signature": {**x["signature"], "signed_message": G.MESSAGE + sha}}


def test_random_tokens(monkeypatch, tmp_path, attack):
    monkeypatch.setattr(G, "trust", lambda: TRUST); monkeypatch.setattr(G, "verify_ed25519", lambda *a: True); monkeypatch.setattr(V, "signed", lambda *a: True)

    def gate(t):
        G.check_token(t, 1500); G.need(t["action_type"] in G.KINDS.values(), "action_type_mismatch"); G.check_signature(t)
        for k in ("repository", "root_commit"): G.need(t["binding"][k] == TRUST[k], "binding_mismatch")          # the part of `fits` that needs no repository
        G.need(t["binding"]["witness"] is None, "binding_mismatch")
    gate(good_hashes(TOKEN)); assert V.check_token(good_hashes(TOKEN), TRUST)
    attack("format", f"{ROUNDS} random tokens, gate against verifier", "never an unorderly end, never accepted by the gate alone", rounds(good_hashes(TOKEN), gate, lambda t: V.check_token(t, TRUST), tmp_path))


def test_random_receipts(tmp_path, attack):
    good = G.make_receipt(good_hashes(TOKEN), "exec-1", H, None, 1000, "COMPLETED", 0, None, 3, {"a.txt": H}, H, {"rename_delta": 0.0, "verdict": "x"})
    # make_receipt writes the rename result as a decimal number or not at all; the schema language cannot say that
    gate = lambda x: (G.fits_schema(x, G.schema("campaign_receipt"), "receipt"), G.need(type(x["execution_accounting"]["rename_delta"]) in (float, type(None)), "decimal"), G.need(G.digest({k: v for k, v in x.items() if k != "receipt_hash"}) == x["receipt_hash"], "hash"))
    def check(x): V.form(x, V.RECEIPT, "receipt"); V.need(V.sha({k: v for k, v in x.items() if k != "receipt_hash"}) == x["receipt_hash"], "receipt_hash")
    gate(good); check(good)
    attack("format", f"{ROUNDS} random receipts, gate against verifier", "never an unorderly end, never accepted by the gate alone", rounds(good, gate, check, tmp_path))


def test_odd_values_refused_by_the_launcher(w, attack):
    good = w.token(); said = {}
    for name, path, value in (("limit with 401 digits", ["binding", "compute_ceiling", "max_task_runs"], 10**400), ("limit as 10.0", ["binding", "compute_ceiling", "max_task_runs"], 10.0), ("commit in capitals", ["binding", "commit_sha"], good["binding"]["commit_sha"].upper()),
                              ("commit with a line break", ["binding", "commit_sha"], good["binding"]["commit_sha"] + "\n"), ("repository in capitals", ["binding", "repository"], good["binding"]["repository"].upper()),
                              ("look-alike letter in the repository", ["binding", "repository"], good["binding"]["repository"].replace("a", "\u0430", 1)), ("empty argument", ["binding", "target", "arguments"], ["run", ""]), ("argument with a zero byte", ["binding", "target", "arguments"], ["run", "2\0"]),
                              ("campaign name that is a path", ["campaign_id"], "../../x")):
        bad = copy.deepcopy(good); at = bad
        for k in path[:-1]: at = at[k]
        at[path[-1]] = value; text = w.refused(resign(w, bad), "refused: "); assert "Error" not in text, text; said[name] = text.strip()[-60:]
    attack("format", "odd numbers and look-alike text in a signed token", "all refused in an orderly way", said)
