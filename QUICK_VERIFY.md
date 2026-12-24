# Quick verify (RSI-X)

```bash
git clone https://github.com/cainstudio/cain-42-rsi-x && cd cain-42-rsi-x
bash quick_verify.sh                        # asks GitHub for the current commit
bash quick_verify.sh --commit <full id>     # or use an id you obtained somewhere else
```

Needs Python 3.12 or newer, git and about 30 seconds.

1. **Authenticity, first.** `verification/authenticate.py` compares every file on disk with the commit published on GitHub. If any file was edited, removed or added, or the version is different, it stops there and runs nothing else.
2. **Pinned list, offline verifier, tamper tests and recomputation**, only if step 1 passed.

The commit id is the trust anchor. It never comes from this folder: GitHub gives it, or you do. It covers **every** tracked file, so the older lists (`verification/SHA256SUMS.txt`, `EVIDENCE_MANIFEST.sha256`) are only a second check. With `--expected-manifest-sha256 <hex>` you can supply that digest too.

| Verdict | Exit | Meaning |
|---|---|---|
| PASS | 0 | These are the published files and the checks passed. Not scientific validation, not external replication |
| FAIL | 1 | The files are not the published ones, or a check failed |
| INCOMPLETE | 3 | GitHub could not be asked and no commit id was given |

## What it cannot do

- **A forger who hands you this folder can also change these scripts.** No program can vouch for itself. Clone from GitHub yourself, or compare the ids by hand. These two must match, and the third must print nothing:

  ```bash
  git ls-remote https://github.com/cainstudio/cain-42-rsi-x.git refs/heads/main
  git rev-parse HEAD
  git status --porcelain --ignored
  ```
- It shows that the files are what the `cainstudio` account published. It does not show that the account published the truth.
- Versions before this check existed do not have it. Their `quick_verify.sh` can be passed by a forger who also updates the checksums.
