# RSIX Unauthorized Execution Gap Matrix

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

| Gap ID | Path | Current state | Required fix | Risk | Status |
|---|---|---|---|---|---|
| G-01 | `run_campaign2.py` direct run | Guard added, default deny | Add mandatory v2 receipt with commit/manifest/protocol/trust-root binding; block import-level execution too | HIGH | PARTIALLY CLOSED |
| G-02 | `run_rsix.py run` direct run | Guard added, default deny | Same as G-01 | HIGH | PARTIALLY CLOSED |
| G-03 | Env override manipulation | Legacy override forbidden for confirmatory; dev override warns | Remove env override entirely for protected runs or make it require signed dev receipt | MED | PARTIALLY CLOSED |
| G-04 | Direct import/call `run_generation`/internal functions | No guard | Move enforcement to execution service boundary or require execution token passed from verified gateway | HIGH | OPEN |
| G-05 | `research/b731b1/so2/so2.py` direct run | No guard | Add guard or classify as non-campaign research with explicit policy | MED | OPEN |
| G-06 | `experiments/baseline_snapshot/code/run_rsix.py` | Runnable snapshot | Mark non-executable / exclude from protected path or guard | LOW/MED | OPEN |
| G-07 | Future campaign scripts (3/4/...) | Not present here | Protected entrypoint registry + CI check + guard boilerplate required | HIGH | OPEN |
| G-08 | Subprocess/alternate launcher | No central gate | Single execution service + OS-level wrapper | HIGH | OPEN |
| G-09 | Same-user code mutation | Manifest check exists in helper but not universal | Immutable image / signed manifest anchored to trusted commit / OS controls | HIGH | OPEN (app-level limit) |
| G-10 | Gateway receipt schema lacks commit/protocol/manifest | v1 schema | v2 schema + verifier | HIGH | OPEN |
| G-11 | Nonce durable but local-file only | Atomic local replace | Distributed/locked store or single-writer service | MED | PARTIALLY CLOSED |
| G-12 | No CI enforcement | No CI run | Add CI workflow for governance tests + path inventory check | MED | OPEN |
| G-13 | `rename_delta == 0.0` unimplemented | Unknown metric | Investigate/define/test | MED | OPEN |
| G-14 | No off-host approver/witness | Design only | Operational provisioning | HIGH (trust claim) | OPEN |
