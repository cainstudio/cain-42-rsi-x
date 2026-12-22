"""Checks signatures on receipts issued before Stage 25.36. For reading history only.

A valid result means "made by someone holding the shared key", and every verifier held that key.
It is not evidence of who approved anything. The gateway refuses these receipts.
"""
import hashlib
import hmac
from typing import Any, Dict

from .receipt import canonical_json


def historical_signature_matches(receipt: Dict[str, Any], key: bytes) -> bool:
    body = {k: v for k, v in receipt.items() if k != "signature"}
    want = hmac.new(key, canonical_json(body), hashlib.sha256).hexdigest()
    return receipt.get("signature_alg") == "HMAC-SHA256" and hmac.compare_digest(want, str(receipt.get("signature")))
