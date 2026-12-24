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

- **A forger who hands you a folder can also change the scripts in it.** No folder can vouch for itself. Never judge a folder with its own script. Download a fresh copy and let that one check it:

  ```bash
  git clone https://github.com/cainstudio/cain-42-rsi-x trusted
  python3 -I trusted/verification/authenticate.py --root /path/to/the/folder
  ```

  Exit 0 means the folder is exactly what is on GitHub now. **Do not run `git status` or other Git commands inside a folder you do not trust:** its settings can start programs, and it can hide changes from Git. If you only want the real files, use the fresh copy and discard the folder.
- It shows that the files are what the `cainstudio` account published. It does not show that the account published the truth.
- Versions before this check existed do not have it. Their own `quick_verify.sh` still accepts them. The check above refuses them.
