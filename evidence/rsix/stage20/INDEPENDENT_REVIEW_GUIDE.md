# Independent review guide

You need Linux, Git and Python 3.12 or newer. Nothing asks for an account. The checks take about a minute; if `/tmp` is small, set `TMPDIR` to a folder with 1 GB free.

## 1. Get the files

```bash
git clone https://github.com/cainstudio/cain-42-rsi-x && cd cain-42-rsi-x
git checkout stage20.27-verified-evidence-release
git rev-parse HEAD            # compare with the branch page on GitHub
python3 -m pip install pytest==9.1.1
```

Do not use `--depth 1`: the checks read older commits.

## 2. Repeat the checks

| Command | What it shows | Expected |
|---|---|---|
| `python3 -B evidence/validate_registry.py` | Hashes, commits, claims, checkpoint bundle and patch | `"ok": true` |
| `python3 -B -m pytest -q -p no:cacheprovider tests` | Receipts, sandbox, authorization, ledger persistence, forged evidence | all pass |
| `python3 -B -m pytest -q -p no:cacheprovider tests/authorization` | Only authorization and restart | all pass |
| `python3 -B verification/offline_verifier.py --root .` | Published research records are consistent | `"ok": true` |
| `python3 -B verification/tamper_tests/tamper_test.py --root .` | Changes to those records are noticed | `"ok": true` |
| `bash quick_verify.sh --commit "$(git rev-parse HEAD)"` | Files equal the commit, plus the checks above | `VERDICT=PASS` |
| `python3 -B evidence/rsix/stage20/stage20.26-authorization-ledger/known_defect_probes.py --root .` | The known gaps are real | ten times `PRESENT` |

Make and check one receipt yourself. This runs a small program in the sandbox, so install Bubblewrap and libseccomp first (`sudo apt install bubblewrap libseccomp2`). The first line lets the evaluator approve itself, which is for local tests only:

```bash
export RSIX_LOCAL_DEV_AUTOAUTH=1 RSIX_LOCAL_AUTH_LEDGER=$(mktemp -d)/ledger.db RSIX_COMMIT=$(git rev-parse HEAD)
python3 -B - <<'PY' > /tmp/receipt.json
import json
from improver.evaluation_engine.evaluator import evaluate_mechanism, make_task_suite
code = "def choose_arm(n_arms, budget, pull, rng):\n    pull(0)\n    return 0\n"
r = evaluate_mechanism({"id": "demo", "kind": "program", "code": code}, make_task_suite("demo", "dev", 1), [0])
print(json.dumps(r["execution_receipt"]))
PY
python3 verification/receipt_verifier.py /tmp/receipt.json     # "ok": true
sed -i 's/"n_failures": 0/"n_failures": 1/' /tmp/receipt.json
python3 verification/receipt_verifier.py /tmp/receipt.json     # receipt_hash_mismatch
unset RSIX_LOCAL_DEV_AUTOAUTH RSIX_LOCAL_AUTH_LEDGER RSIX_COMMIT
```

## Stage 20.32

After the setup of Stage 20.31 below, on branch `stage20.32-measurable-improvement`:

```bash
D=evidence/rsix/stage20/stage20.32-measurable-improvement
python3 -B verification/ledger_verifier.py $D/paired-run-ledger.json.gz        # the recorded run
(cd $D && python3 -B analyze.py lineages.json | diff - RESULT.txt) && echo same  # the verdict from the raw lineages
RSIX_REQUIRE_SANDBOX=1 python3 -B $D/governance_invariants.py                  # about 2 minutes
python3 -B evidence/rsix/stage20/negative-pilot-diagnosis/diagnose.py          # what the 2026-12-20 pilot proposed
python3 -B run_rsix.py run --approver local-dev --engine paired --out /tmp/rsix-paired   # a new run, about 5 minutes
```

Where to attack: get a worse candidate through an exam, get a second exam for the same candidate, or adopt without one.

## Stage 20.31

Needs Linux, root, Bubblewrap, libseccomp and a clean clone. The sandbox tests are skipped without root unless `RSIX_REQUIRE_SANDBOX=1` makes that a failure.

```bash
git clone -b stage20.31-durable-adoption-transaction https://github.com/cainstudio/cain-42-rsi-x && cd cain-42-rsi-x
RSIX_REQUIRE_SANDBOX=1 python3 -B -m pytest -q -p no:cacheprovider tests
D=evidence/rsix/stage20/stage20.31-adoption-transaction
python3 -B verification/ledger_verifier.py $D/legacy-run-ledger.json.gz     # recorded runs
python3 -B verification/ledger_verifier.py $D/race-run-ledger.json.gz
python3 -B run_rsix.py run --approver local-dev --out /tmp/rsix-run         # a new run, about 4 minutes
python3 -B verification/ledger_verifier.py /tmp/rsix-run/governance/ledger_export.json
python3 -B run_rsix.py recover --approver local-dev --out /tmp/rsix-run     # safe at any time
```

Where to attack: approve something without the key in production, use one approval twice, adopt with a receipt of something else, kill a run and find a state that `recover` does not explain, or change an exported ledger so that the verifier still accepts it.

## 3. Inspect the checkpoint

```bash
B=evidence/rsix/stage20/stage20.24-checkpoint/rsix-stage20-24-governance.bundle
sha256sum "$B"      # e6f7f69eee318a74f8f86cb71fdd443f56c248836aa7eb1f3a9a718d00c43d83
git bundle verify "$B"
git fetch "$B" stage20.24-governance-checkpoint:refs/heads/review/stage20.24
git merge-base --is-ancestor review/stage20.24 HEAD || echo "not integrated"
```

## 4. Run the loop

This section is about the older commit `304c6e0`; check it out first. For the present code see [Stage 20.31](#stage-2031).

At `304c6e0` a default run stops at the first invented program. With this workaround it finishes in about a minute. **Never use `--out .`: it overwrites the frozen evidence.**

```bash
OUT=$(mktemp -d); mkdir -p "$OUT"/inventions/{candidates,validated}
RSIX_COMMIT=$(git rev-parse HEAD) python3 -B run_rsix.py run --out "$OUT"
```

Its results are not comparable with the published G0 to G5, because the policy search refuses invented programs in this version. To reproduce the published numbers, use `main`:

```bash
git checkout e49e58dd679c0f1297c8a4c00f3d167e4bae0f54
python3 -B verification/reexecute.py
```

## 5. Where to attack

- Get a program to run without a valid approval, in a way that the ten probes do not cover.
- Make `consume` accept one approval twice, from two processes at once.
- Kill the program between consumption and the receipt, and find out what the ledger says.
- Escape the worker. The [threat model](../../../SECURITY_THREAT_MODEL.md) lists what is assumed.
- Change an artifact, a commit or a claim so that `validate_registry.py` still passes.
- Find a sentence that says more than its evidence.

These checks cannot show that the authors told the truth, that the host was honest, or that recursive self-improvement works.
