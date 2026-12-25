# Reproduce

Linux, Python 3.12 or newer, Git, OpenSSL. The sandbox tests also need Bubblewrap and root.

```bash
git clone -b stage20.33-adaptive-improver https://github.com/cainstudio/cain-42-rsi-x && cd cain-42-rsi-x
D=evidence/rsix/stage20/stage20.33-adaptive-improver
(cd $D && sha256sum -c SHA256SUMS.txt)
python3 -B verification/ledger_verifier.py $D/adaptive-run-ledger.json.gz    # imports no RSI-X code
python3 -B verification/replay_adaptive.py $D/adaptive-run-ledger.json.gz    # repeats all five searches
(cd $D && python3 -B explore.py analyze fresh-1.json | diff - fresh-1.txt)   # statistics from raw data
RSIX_REQUIRE_SANDBOX=1 python3 -B $D/adversarial_results.py                  # all attacks, under a minute
python3 -B $D/record_run.py /tmp/new-run                                     # a new signed and witnessed run
```

**Run the loop with a witness yourself.** Put the witness on another machine if you can:

```bash
python3 scripts/witness.py init ~/witness
export RSIX_WITNESS_COMMAND="python3 $PWD/scripts/witness.py serve-one $HOME/witness" RSIX_WITNESS_PUBLIC_KEY_FILE=$HOME/witness/witness.pub
python3 -B run_rsix.py run --approver local-dev --engine adaptive --out /tmp/rsix-adaptive
```

A new run draws new exams, so its numbers differ. The searches are the same. `record_run.py` and `adversarial_results.py` overwrite their result files here.
