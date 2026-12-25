"""Client side of the outside witness (scripts/witness.py). It starts a command and checks the signed answer.

The command normally reaches another machine, for example `ssh witness@host witness.py serve-one HOME`. Started locally
under the same account, the witness only shows that the protocol works: it is then not independent.
"""
from __future__ import annotations
import json, os, shlex, subprocess
from pathlib import Path
from .authorization import AuthorizationError, _canon, _require, verify_ed25519


class Witness:
    def __init__(self, command, public_key: str):
        self.command, self.public_key = list(command), public_key

    @classmethod
    def from_environment(cls):
        """RSIX_WITNESS_COMMAND and RSIX_WITNESS_PUBLIC_KEY_FILE, both or neither."""
        command, key = os.environ.get("RSIX_WITNESS_COMMAND"), os.environ.get("RSIX_WITNESS_PUBLIC_KEY_FILE")
        _require(bool(command) == bool(key), "witness_needs_command_and_public_key")
        return cls(shlex.split(command), Path(key).read_text()) if command else None

    def ask(self, ask: str, **details):
        try:
            run = subprocess.run(self.command, input=_canon({"ask": ask, **details}), capture_output=True, timeout=60)
            reply = json.loads(run.stdout)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            raise AuthorizationError(f"witness_unavailable:{type(exc).__name__}") from exc
        _require(reply.get("ok") is True, f"witness_refused:{reply.get('refused')}")
        self.verify(reply["entry"])
        _require(reply["entry"]["ledger_id"] == details["ledger_id"], "witness_entry_mismatch")
        _require(ask == "latest" or (reply["entry"]["kind"], reply["entry"]["head"]) == (ask, details["head"]), "witness_entry_mismatch")
        return reply["entry"]

    def latest(self, ledger_id: str):
        return self.ask("latest", ledger_id=ledger_id)

    def verify(self, entry) -> None:
        _require(isinstance(entry, dict), "witness_entry_malformed")
        body = {k: v for k, v in entry.items() if k != "signature"}
        _require(verify_ed25519(self.public_key, _canon(body), str(entry.get("signature"))), "witness_signature_invalid")
