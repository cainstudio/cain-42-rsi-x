# Stage 10.14: Environment Containment (M1) and Credential Security (M2)

No secret value appears in this file, in any log, or in any commit.

Credentials are identified only by **fingerprint**, meaning the first 12 (tokens) or 10 (passwords) hex characters of the SHA-256 of the secret. A fingerprint cannot be reversed into the secret.

## M1: Environment containment (checked 2026-12-21)

| Check | Result |
|---|---|
| Stage 10.12 experiment processes and the 10.12 publisher watcher | **Terminated.** Six processes plus the watcher (and its `sleep` child) were stopped by explicit PID with user approval. Re-checked: none alive, no zombies |
| 10.12 result files | Still 0 bytes, with no success marker (no late write occurred) |
| Old publisher scripts (`publish_10_12.sh`, two copies) | Execute bit removed (`chmod a-x`); contents preserved |
| root crontab | Only `@reboot restrict_exposed_ports.sh`, which has no git, push or publish |
| `/etc/cron.d` | Only `e2scrub_all` |
| `at` queue | `at` not installed |
| systemd timers | None invokes git, push or publish. `cain-mr-autoheal.sh` was inspected: no git, push or publish |
| Git hooks in local clones | None active (only `*.sample` files) |
| Automatic push to main | **No automatic mechanism found.** `publish14.py` refuses `main` and `master` by design (P07) |
| Unrelated processes | Not touched |
| **Residual R1** | An `opencode` agent runs as root (a server, a PTY daemon and an interactive session). It has the same file and credential access as root. It was *not* stopped (it is unrelated, and the rules forbid killing unrelated processes). Writes to the repo by it cannot be ruled out. **User action:** stop it, or confirm it is idle, before trusting host-produced evidence |

## M2: Credential exposure inventory (locations only)

| Fingerprint | Kind | Exposure locations (category) | Status |
|---|---|---|---|
| `4cac0b32ba64` | GitHub classic PAT (the "previously exposed classic token") | git credential store (`~/.git-credentials`); Claude Code prompt history; 2 Claude Code session transcripts | **COMPROMISED.** Revoke |
| `b41536467fcc` | GitHub classic PAT (current `gh` CLI login) | `gh` hosts file; Claude Code prompt history; 2 session transcripts; opencode local DB | **COMPROMISED** (it was pasted into chat). Revoke |
| `d9c8e890e258` | GitHub classic PAT | Claude Code prompt history; 2 session transcripts; opencode local DB | **COMPROMISED.** Revoke |
| `099e730788c4` | GitHub classic PAT | embedded in the remote URL of a scratch clone under `/tmp/opencode/…/.git/config`; opencode local DB | **COMPROMISED.** Revoke |
| `5cdf10d60a98` | GitHub OAuth token (Copilot CLI) | Copilot config file | Treat as exposed. Revoke or re-login |
| P1, P2 (fingerprints withdrawn, see erratum E2) | passwords seen in shell history | `~/.bash_history` (**25 lines removed**, exact matches only; file mode 0600 kept); one Claude Code session transcript of this audit (it echoed shell history before the cleanup) | **COMPROMISED.** Rotate now |

These are **not** credentials:
- `bf4722b7db40`: a synthetic test fixture in the leak-guard tests;
- `ghs_`-like byte sequences inside a SciPy shared object (false positives).

### Actions taken
1. Removed the 25 exact lines containing the two passwords from `~/.bash_history`. No other line was changed.
2. Read no secret values into any log or commit. All matching was done by fingerprint.
3. Repository audit:
   - the remote URL has no credentials;
   - 1287 unique blobs on all branches were scanned for GitHub token formats, PEM private keys and both password fingerprints: **0 hits** (the password part of this check was defective; see erratum E1);
   - the publisher gate repeats this scan on every file it publishes (G4).
4. Stage 10.14 evidence contains:
   - **no** private keys (the export excludes `*.key`; gate G4 refuses them);
   - **no** unredacted 10.12 archive (it stays local only, under `/root/stage10_13/00_stage10_12_evidence_archive`);
   - **no** shell history.

### Actions pending (user, in this order)
1. **Revoke** `4cac0b32ba64`, `b41536467fcc`, `d9c8e890e258` and `099e730788c4` in GitHub → Settings → Developer settings → Personal access tokens (classic). Also revoke the Copilot OAuth grant, or log out of Copilot.
2. **Rotate** both passwords (P1, P2) wherever they are used.
3. After confirming revocation, the agent will remove:
   - `~/.git-credentials`;
   - the `credential.helper store` and `credential.https://github.com.username` lines in `~/.gitconfig`;
   - the token embedded in the opencode scratch clone's remote URL.

   Removal waits for revocation, so that a still-valid token is not merely hidden.
4. **Create a fine-grained token** restricted to `cainstudio/cain-42-rsi-x`:
   - Contents: Read and write;
   - Metadata: Read;
   - nothing else;
   - short expiry.

   Install it yourself (for example `gh auth login` in your own terminal). The agent never asks for, reads or prints it.
5. In the two open interactive shells, run `history -c; unset HISTFILE` before exiting. Otherwise bash may write the old in-memory history, including the password lines, back to disk.
6. Purge the old Claude Code prompt history and transcripts, and the opencode DB, if you do not need them. They contain the tokens (and one transcript the passwords). The agent did not edit them.

### What is NOT claimed
Credentials are **not** claimed secure. The live validity of the tokens could not be checked: an attempted API check was blocked by the session's safety policy and was not retried. Until steps 1–4 are confirmed, every listed credential must be treated as valid and in an attacker's hands.

## Errata and remediation status (added after 10b06e0)

**E1: the 82195df password check was defective.** G4 hashed single words and compared them with fingerprints of whole
shell-history lines, so it could not match either password. Every "0 password hits" claim made with it (above, and in the
82195df publication checks) is withdrawn. Token, PEM and `*.key` checks were not affected. 10b06e0 replaces it with
`publish/secret_detector14.py`: exact matching by HMAC against a private registry kept off the repository, shell-aware candidate
extraction, and fail-closed handling. Tests: `publish/test_secret_detector14.py` (74 cases), publisher self-test P12-P15.

**E2: the password fingerprints are withdrawn.** Each password was a whole history line, so the "line fingerprints" in earlier
versions of this file and of `publish/publish14.py` (commit f523a8d) are truncated SHA-256 hashes of the passwords (40 bits).
They are not a usable secret, but they can confirm a guess. They are no longer in the current tree. They stay in history,
because history is not rewritten. **Rotation is the remedy**: once P1 and P2 are rotated, the fingerprints have no value.

**Status (2026-12-21), as stated by the owner and checked locally:**

| Item | Status |
|---|---|
| Tokens C1-C5 (the 5 fingerprints above) | **NOT revoked.** Treat as live |
| Passwords P1, P2 | **NOT rotated** |
| Replacement fine-grained token | Not installed |
| Root opencode agent (R1) | **Terminated** with owner authorization (3 processes, identity-checked). No restart at 0/60/300 s; no publisher or repository writer observed. The binary is still installed |
| Historical copies | Exact secrets redacted in place, nothing deleted: prompt history, 4 old session transcripts, opencode DB (integrity ok, vacuumed). Registry rescan: 0 matches |
| Active credential stores (4) | **Untouched**, waiting for revocation |
| Current audit-session transcript | Still holds P1, P2. To be redacted after the session ends |

**Public repository scan:** see `evidence/reverify_10b06e0/PUBLICATION_SECRET_SCAN.json`. It covers every object reachable on the
public remote (anonymous clone) and on the local branch, checked against the private registry (C1-C5, P1, P2) plus token and PEM patterns.

The incident is **not contained** while any credential above is live.
