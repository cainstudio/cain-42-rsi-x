# RSIX Missing Security Test Matrix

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

| Test | Required | Current | Status |
|---|---|---:|---|
| Missing authorization | Yes | covered for run_campaign2/run_rsix | PARTIAL |
| Forged signature (v2 campaign receipt) | Yes | covered in old gateway tests, not v2 helper | OPEN |
| Wrong approver key | Yes | old gateway covered | PARTIAL |
| Expired receipt | Yes | old gateway covered | PARTIAL |
| Replayed nonce | Yes | old gateway + durable restart covered | PARTIAL |
| Concurrent consumption race | Yes | no | OPEN |
| Commit substitution | Yes | no | OPEN |
| Dirty working tree | Yes | no | OPEN |
| Manifest substitution | Yes | no | OPEN |
| Protocol substitution | Yes | no | OPEN |
| Campaign-ID substitution | Yes | no | OPEN |
| Action-type substitution | Yes | confirmatory override covered | PARTIAL |
| Path manipulation | Yes | no | OPEN |
| Direct script execution | Yes | 2 scripts covered | PARTIAL |
| Subprocess bypass | Yes | no | OPEN |
| Alternate launcher bypass | Yes | no | OPEN |
| Worker-level bypass | Yes | no | OPEN |
| DB tampering | Yes | no | OPEN |
| Crash recovery / uncertain state | Yes | no | OPEN |
| Receipt truncation/corruption | Yes | no | OPEN |
| Independent receipt verification | Yes | old verifier exists | PARTIAL |
| rename_delta == 0.0 | Requested | not implemented/defined | OPEN |
