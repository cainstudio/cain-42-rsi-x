# How to verify

Needs git, openssl 3 and Python 3.10 or newer; steps 2 and 3 need Python 3.12.

## 1. This package, about five seconds
```bash
python3 -I -B governed-rsi/verify_package.py
```
Expected: 20 lines starting with `ok`, then `RESULT: as documented`. Compare the printed digest with one you got from somewhere else.

## 2. The attack tests, about seven minutes
```bash
git clone -b research/stage20-36-2-complete-authorization https://github.com/cainstudio/cain-42-rsi-x.git gate && cd gate
git checkout c2414c1dbd97b2159a54c49e78313ee445e647ed
python3 -m venv ../env && ../env/bin/pip install pytest==9.1.1
../env/bin/python -B -m pytest -q -p no:cacheprovider tests/authorization_v2
```
Expected: 115 passed. Linux only.

## 3. The published campaigns, about 90 seconds
```bash
bash quick_verify.sh
```

## 4. A receipt from someone else
```bash
python3 -I -B governed-rsi/verifier/campaign_receipt_verifier.py receipt RECEIPT.json --trust TRUST.json --repo CLONE \
  --protocol PROTOCOL.json --export LEDGER.json --files FOLDER --log OUTPUT.txt --witness-log LOG.jsonl
```
Take the trust file from the reviewed repository, and the witness log from the witness, **not from the operator**.

## What a PASS does not mean
That the numbers are right, that the program really ran, that approver and witness are different people, or that nothing else ran without a receipt.
