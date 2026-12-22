# CAIN-42 action receipts: specification (development, version 1)

Rule: NO AUTHORIZATION -> NO EXECUTION. The improver proposes; the service decides, runs and records.
This component is separate from Stage 20. Stage 20 did not run under it.

## Parties
- **Improver**: any process whose user id is listed in `actors` of the policy. It reaches the service only through a Unix socket. Its identity is the user id reported by the kernel, never a field it sends.
- **Service**: one root process (authority and execution gateway). Holds the authority key (Ed25519). Decisions are made by the MCPGate Core policy engine (default deny) on facts the service computes itself.
- **Owner**: holds a second Ed25519 key. The service knows only the public key. Owner commands are signed and carry the log identity and a sequence number.

## Socket protocol
One JSON object per line, one reply per line. Files are `{"name": "base64"}`; names match `[A-Za-z0-9_.-]{1,64}` and do not start with a dot.
`payload_sha256` = SHA-256 of canonical JSON of `{name: sha256(content)}`. Canonical JSON: sorted keys, separators `,` and `:`, UTF-8, not ASCII-escaped.
- `{"cmd":"propose","operation","generation","hypothesis","target","limits","permissions","files"}` -> `{"ok":true,"proposal_id","receipt"}`, or `{"ok":true,"pending":true,...}`, or `{"ok":false,"error"}`
- `{"cmd":"execute","receipt","files"}` -> `{"ok":true,"outcome":{...}}` or an error
- `{"cmd":"status"}` -> current generation, policy hash, log identity, log length and head, stopped or not
- `{"cmd":"owner","body":{"action","instance","seq",...},"sig"}`: actions `revoke` (receipt_id), `stop`, `resume`, `rollback` (generation), `approve` (proposal_id, payload_sha256)

## Operations
| Operation | Payload | Target | Allowed when |
|---|---|---|---|
| run_experiment | program with `main.py` | `sandbox` | generation is current, hypothesis given, limits and permissions inside the policy, budgets left |
| evaluate | the same program | receipt id of its completed experiment | that experiment succeeded with this exact payload in the current generation, and was not evaluated before |
| inherit | the same program | `generation:N+1` | the frozen evaluator passed this exact payload in the current generation |
| change_policy | `policy.json` | `policy` | never by the service alone: waits for an owner signature on the payload hash |
Everything else is refused. The evaluator reads the program's recorded output, never runs the program, and its answers are not visible to the program.

## Receipt
Signed body: type, receipt_id, instance (log identity), proposal_id, actor (name, uid), generation, operation, target, payload_sha256, policy (version, sha256), permissions, limits, issued, expires, nonce, key.
A receipt is valid for one execution by the same actor. Status and evidence are not in the receipt but in the log, under the receipt id.
Execution is refused if: the signature is wrong; the receipt is not the logged one; it is expired, revoked, already claimed, issued under another policy or generation or for another actor or log; the payload differs; the service is stopped.
The claim is written to disk before anything runs. After a crash a claimed receipt stays used. A program left over from a crashed service stays inside its sandbox and time limit, is killed when the service starts again, and counts as failed. The service tests its sandbox at every start and refuses to run if it does not work.

## Execution limits
Each program runs in its own systemd unit: temporary unprivileged user, no network, no capabilities, read-only system, /root and the service folder hidden, a 16 MB memory-backed /tmp, and ceilings for memory (no swap), tasks, processor share, wall time and output size. Exceeding one ends the run as failed. Revocation, stop and the file `STOP` in the service folder end a running program within about one second. `resume` needs the owner.

## Log
Append-only JSON lines. Entry: n, time, kind, data, prev; `hash` = SHA-256 of the canonical entry; `sig` = authority signature on the hash. Kinds: GENESIS, PROPOSED, DECIDED, DENIED, CLAIMED, COMPLETED, REVOKED, STOPPED, RESUMED, GENERATION, ROLLBACK, POLICY, OWNER_PENDING.
Refused requests are logged too. If an entry cannot be written the service exits at once, so nothing runs unrecorded. The service refuses to start if the log is broken or shorter than its separately stored head. `verify_log.py` checks a log offline with its own signature code. Someone who holds the authority key can rewrite the whole log; only a head published elsewhere (`--anchor N:HASH`) shows that.

## Bytes, time, restart
- Signed bytes: receipt `cain-receipt:` + canonical body; log entry `cain-log:` + hash in hex; owner command `cain-owner:` + canonical body. Signatures are hex. Python's JSON number formatting is used.
- The service hashes the bytes received on the socket and runs those same bytes from its own folder. It never reads a path chosen by the improver.
- Time is the host clock (Unix seconds). A clock set back would extend a receipt; the claim still limits it to one use.
- Claimed, revoked, stopped, generation and owner sequence are rebuilt from the log at every start. There is no second database. A log ending in a partial entry stops the start; repairing it is a manual owner decision.
- Users: service root (key and log readable by root only); improver any listed unprivileged user; programs run as a temporary user.
- Errors are plain text in `error`; every refusal has `ok:false`.

## Not covered
Root on the host, the kernel, and theft of the authority key. Authority and gateway are one process. Hidden information in outputs. Request flooding: the log stops accepting proposals at `max_log_entries`.
