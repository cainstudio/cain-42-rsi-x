# GitHub credential incident report

**Status: NOT CONTAINED.** Three exposed tokens still work. Only the account owner can revoke them.

No token value appears in this report. Tokens are named by the first 10 hex digits of their SHA-256 hash.

## What was exposed

All three are classic personal access tokens with full administrative rights over the whole account, including deleting repositories. When last tested on 2026-12-22, all three worked.

| Token | Expires (UTC) | Where it was found | Local copy |
|---|---|---|---|
| `4cac0b32ba` | 2027-01-17 21:21 | git's stored-credentials file | Removed |
| `b41536467f` | 2027-01-19 12:05 | GitHub CLI login; two local chat transcript files, because it was pasted into a chat | CLI login removed; transcripts left as they are |
| `099e730788` | 2027-01-18 07:56 | Remote URL of another local clone, in a world-readable file | Removed from the URL |

A fourth token, pasted into a chat on 2026-12-20 at about 13:45, was not found on disk. Its state is unknown.

A separate GitHub sign-in used by Copilot also exists on the machine. Nothing shows it was exposed, so it was left alone.

## A correction

Stage 25.35 (commit `824c73a`) was pushed with `b41536467f`, a token that had been exposed. An earlier statement that the push avoided exposed tokens was wrong.

## What was checked

| Place | Result |
|---|---|
| This repository: 8,504 stored file versions and all commit messages | No GitHub, AWS or Anthropic key pattern and no private key |
| This repository on GitHub | No secret-scanning alerts, Actions secrets or deploy keys. Workflows use no secrets and have read-only access |
| Local disk: home, temporary, system configuration and log folders | Only the copies listed above. Files over 30 MB and package folders were skipped. A repeat scan after the removal found only the two transcript files. |
| Account: webhooks, deploy keys, collaborators on 1,058 repositories | No webhooks, deploy keys or outside collaborators found |
| Secret-scanning alerts on the other repositories | 1,028 repositories have none. 29 could not be checked because alerts are unavailable there. One public repository has an open alert for a payment provider key, unrelated to these tokens. Its details went to the owner directly |
| Public activity since 19 December | 279 events, all by the account itself: 155 pushes, 120 creations and 4 pull requests. This cannot show whether the owner or someone holding a token made them |
| GitHub security log | **Not reviewed.** `cainstudio` is a personal account, so the organization audit-log API does not apply. Only the owner can open the log |

## What the owner must do

1. Open **Settings → Developer settings → Personal access tokens → Tokens (classic)**. Delete the three tokens above, which can be recognized by their expiry times, and any other classic token that is not needed. That should include the one from 2026-12-20.
2. Open **Settings → Security log**. Look for sign-ins, token use, new keys, new repositories or permission changes you do not recognize since 2026-12-18.
3. Create a **fine-grained** token limited to `cain-42-rsi-x`: Contents read and write, Workflows read and write, Actions read. Give it a short expiry and no administration permission.
4. Sign in on the machine by typing it into `gh auth login`. Do not paste it into a chat.
5. Deal with the payment-key alert separately.

## Before this can be called contained

- [ ] Each old token is refused by GitHub (HTTP 401)
- [ ] The security log has been reviewed
- [ ] The new token works on this repository and is refused for administration and for another repository

Until then nothing is published from this machine, so Stage 25.36 exists only as local commits.
