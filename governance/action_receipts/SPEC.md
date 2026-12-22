# CAIN-42 action receipts: specification (development, version 1)

Rule: NO AUTHORIZATION -> NO EXECUTION. The improver proposes; the service decides, runs and records.
This component is separate from Stage 20. Stage 20 did not run under it.

## Parties
- **Improver**: any process whose user id is listed in `actors` of the policy. It reaches the service only through a Unix socket. Its identity is the user id reported by the kernel, never a field it sends.
- **Service**: one root process (authority and execution gateway). Holds the authority key (Ed25519). Decisions are made by the MCPGate Core policy engine (default deny) on facts the service computes itself.
- **Owner**: holds a second Ed25519 key. The service knows only the public key. Owner commands are signed and carry the log identity and a sequence number.

## Socket protocol
The service opens two sockets: SOCKET for every local user, at most 8 connections per user, further ones are closed at once; and SOCKET.owner, which only root can open and which has places of its own, so that a flood cannot delay the owner. Owner commands work on both. The service needs SPEC.md in its folder: `init` records its hash.
`permissions` must be the empty object `{}`. The hypothesis needs at least 20 characters.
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

Every operation, including `evaluate` and `inherit`, needs its own receipt and its own `execute`. For `inherit` nothing is run: the service copies the program into the generation folder and moves the generation number. All conditions are checked again at execution, so of two approved receipts for the same step only the first works.
Pass rule: score >= score of the current generation (or `baseline_score` at generation 0) + `min_gain`.
**The improver learns each evaluation outcome.** One evaluation per experiment and `max_experiments_per_generation` limit how often it can try; that still leaks information about the evaluator, so a pass here is not a held-out result.
After `rollback`: every earlier receipt and every pass is void, and the exact programs of the removed generations can never be inherited again (a changed copy counts as a new program). A generation number can then be used again; the log tells the two apart by receipt id and payload hash.

## Receipt
Signed body: type, receipt_id, instance (log identity), proposal_id, actor (name, uid), generation, operation, target, payload_sha256, policy (version, sha256), permissions, limits, issued, expires, nonce, key.
A receipt is valid for one execution by the same actor. Status and evidence are not in the receipt but in the log, under the receipt id.
Execution is refused if: the signature is wrong; the receipt is not the logged one; it is expired, revoked, already claimed, issued under another policy or generation or for another actor or log; the payload differs; the service is stopped.
The claim is written to disk before anything runs. After a crash a claimed receipt stays used. A program left over from a crashed service stays inside its sandbox and time limit, is killed when the service starts again, and counts as failed. The service tests its sandbox at every start and refuses to run if it does not work.

## Execution limits
Each program runs in its own systemd unit: temporary unprivileged user, no network, no capabilities, read-only system, /root and the service folder hidden, one writable folder (/mnt, private, 16 MB, in memory; /tmp, /var/tmp and /dev/shm are read-only), private inter-process communication, and ceilings for memory (no swap), tasks, processor share, wall time and output size. Exceeding one ends the run as failed. Revocation, stop and the file `STOP` in the service folder end a running program within about one second. `resume` needs the owner.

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

- Owner `seq` starts at 1 and rises by exactly one per accepted command; refused commands do not count.
- JSON: NaN, Infinity and numbers too large for a float are refused. Of duplicate keys the last one counts. Limits and generation must be integers (`1.0` is refused). File names are ASCII. Texts that are not valid Unicode are refused. Base64 with spare bits is accepted: only the decoded bytes count. Inputs are re-encoded before hashing, so the spelling of a request never matters.
- The policy file is read and its hash checked for every proposal and every execution.
- Background processes end with their unit.
- Every log entry is forced to disk before the next step.

## Not covered
Root on the host, the kernel, and theft of the authority key. Authority and gateway are one process. Hidden information in outputs. Request flooding: the log stops accepting proposals at `max_log_entries`.
