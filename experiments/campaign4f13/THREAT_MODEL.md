# Threat Model (4F.13 bounded)

## Closes (in tested scope)
- Caller-controlled self-authorization bypass: operation no longer accepts caller-supplied ledger object; requires HMAC-signed record verified against trusted key path and consumes in trusted ledger path.
- Replay/expiry/wrong-binding/concurrent double-consume rejected; state unchanged on rejection.

## Still possible / out of scope
- Same-privilege process can modify env vars/key/ledger paths (documented limitation; needs OS-level custody).
- No external signer/independent approval service.
- Only one operation protected; no universal enforcement.
- SQLite WAL atomicity assumed (tested for basic concurrency).
