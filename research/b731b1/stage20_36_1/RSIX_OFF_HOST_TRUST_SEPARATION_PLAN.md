# RSIX Off-Host Trust Separation Plan

Status: READ-ONLY FORENSIC/DESIGN (no code changes, no merge/rebase/cherry-pick, no campaigns, no key generation)
Date: 2026-12-25
Author: session (automated inspection)
Repo: /root/la-rsix-2026-12-18/10_working/cain-42-rsi-x
Branch: research/b731b1
HEAD: 7fa2ebea6efaf846e01d2235faa052a9ab660d23
origin/main: e49e58dd679c0f1297c8a4c00f3d167e4bae0f54
Engineering baseline (Stage 20.35/36 line): db1ed59be0bcd354fc8a334caa2c382a80d37433
Merge-base(main,HEAD): 4d443f380f23ded0d206a48cffe9a691cac7385f
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## Status: DESIGN ONLY. Not provisioned. No production keys generated/exposed.

## Plan
1. **Off-host approver**: generate Ed25519 key on offline/HSM host; export public key only; store private key under dual control.
2. **Separate-host witness**: independent host/service signs receipt hash + ledger checkpoint after verifying signature/protocol/manifest.
3. **Independent verification key**: published verifier key/root set; verifier checks approver + witness signatures.
4. **Custody/access**: least privilege; no private key in repo/env/CI logs.
5. **Rotation/revocation**: signed revocation record in append-only ledger; trust-root update requires governance authority receipt.
6. **Single-use authorization**: nonce consumed atomically in durable store before execution; witness records consumption.
7. **Witness receipt**: includes receipt hash, commit, protocol hash, manifest hash, nonce, timestamp, witness signature.
8. **Recovery/audit**: freeze on compromise; revoke key; replay ledger verification; publish incident record.

## Readiness boundary
Do not claim independent trust separation until provisioned and evidenced.
