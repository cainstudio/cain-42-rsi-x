"""Creates the signed grant. usage: authorize19.py KEYFILE keygen | sign HOURS
The key stays outside the repository. It belongs to the project: a valid signature proves order and integrity, not independent approval."""
import json, os, secrets, sys, time; from pathlib import Path
S = Path(__file__).resolve().parent; sys.path.insert(0, str(S))
from auth12 import ed25519_public_from_seed, ed25519_sign
from run19 import BOUND, sha
k = Path(sys.argv[1])
if sys.argv[2] == "keygen":
    k.parent.mkdir(parents=True, exist_ok=True); fd = os.open(k, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600); os.write(fd, secrets.token_bytes(32)); os.close(fd); print(ed25519_public_from_seed(k.read_bytes()).hex())
else:
    C = json.loads((S / "prereg.json").read_text()); seed = k.read_bytes(); assert ed25519_public_from_seed(seed).hex() == C["grant_pubkey"], "key does not match prereg.json"
    sys.path.insert(0, str(S / "src")); import eval19; eval19.h3()          # refuses without a valid H3 record
    assert C["train_round"] > 0 and C["max_runs_final"] > 0
    import subprocess; b0 = (S / "prereg.json").read_bytes(); subprocess.run([sys.executable, str(S / "registry.py")], check=True, capture_output=True); assert (S / "prereg.json").read_bytes() == b0, "contrast registry was stale: it has been regenerated, review and commit it, then sign"
    assert all(q["replicates"] == (C["mechanism_replicates"] if q["name"].startswith("MECH ") else C["replicates"]) for q in C["contrasts"])
    now = int(time.time()); b = {"campaign": "CAIN-42 Stage 20", "issued_unix": now, "expires_unix": now + int(float(sys.argv[3]) * 3600), "phases": ["train", "final"], "max_runs_train_per_rep": C["max_runs_train_per_rep"], "max_runs_final": C["max_runs_final"], "sha256": {p: sha(S / p) for p in BOUND},
        "not_authorised": ["changes to main or other branches", "other repositories", "public status changes", "self-extension of this grant"], "issuer": "project-held key; not an independent party"}
    (S / "grant.json").write_text(json.dumps({"body": b, "sig": ed25519_sign(seed, json.dumps(b, sort_keys=True, separators=(",", ":")).encode()).hex()}, indent=1)); print("grant written, expires", time.strftime("%F %T UTC", time.gmtime(b["expires_unix"])))
