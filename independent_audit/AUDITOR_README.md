# CAIN-42 independent audit kit

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**

This kit lets someone who does not trust CAIN-42 check its published RSI evidence on their own computer. It needs no CAIN account, server, API, engine or permission. It is ordinary Python you can read in an afternoon (about 1,350 lines, standard library only).

**Who wrote it.** The same AI development system that produced the CAIN-42 evidence wrote this kit. So treat the kit itself as something to audit, not to trust:
- read the source;
- run the attack suite;
- change the evidence yourself and see what it catches;
- write your own checks.

Its independence is architectural: no CAIN code is imported or executed, and CAIN's verdicts are never used as inputs. It is not organisational independence.

## Run it: one command, about 30 seconds

```bash
git clone --depth 1 -b stage17-kit-integrity-2026-12-23 https://github.com/cainstudio/cain-42-rsi-x.git cain42-audit
sh cain42-audit/independent_audit/run_audit.sh
```

- On Windows, or without `sh`, run `python3 cain42-audit/independent_audit/independent_audit.py --all --fetch` instead.
- **Anchor the kit:** set `KIT_COMMIT` to a full commit id you got from outside this repository. The run fails if the kit is another version. Without it the report says UNANCHORED, because nobody can detect a kit that was edited and committed again from inside that kit.
- `AUDIT_OFFLINE=1` forbids downloads, so missing evidence is an error. By default, missing evidence is downloaded again, and the report records that under `evidence_download`.
- Add `--network` to compare the pinned commits with GitHub's current branch heads.
- Measured: 27.8 s from a cold start, of which 1.5 s was the anonymous 11 MB evidence download and 26.2 s the audit, including 15 tampering attacks (version of 22 December; the version of 23 December has 18 and also re-hashes every downloaded object).
- For replication beyond verification, see `docs/REPLICATE.md`.
- **No install at all:** the badge at the top of the main README links to the same audit, run on GitHub's machines after every change to main and once a day; the full report is shown on the run page. That run is triggered by the project's own repository, so it is a convenience, not an independent result. For independence, run the two commands yourself, or fork the repository and run the `independent-audit` workflow in your own account (Actions tab → Run workflow).

Requirements:
- Python ≥ 3.10 (developed on 3.14);
- `git` ≥ 2.20 (developed on 2.53);
- network only for the download and for `--network`.

No third-party packages, so no lockfile is needed.

Outputs:
- `audit_output/audit_report.json`: every check, its expected and actual values, the evidence it read, the negative controls, the independently computed values, the runtime and the environment.
- `audit_output/AUDIT_REPORT.md`: a readable forensic report.

## What one run does

| # | Check | How (independently) |
|---|---|---|
| 1 | Evidence completeness | every file the claim registry depends on exists at its pinned commit |
| 2–3 | SHA-256 integrity and manifests | 11 published manifests re-hashed file by file; every git object re-hashed (SHA-1) as read |
| 4–5 | Provenance and history | pinned commits re-hashed and parsed by the kit; parents, subjects and ancestry walked by the kit; optional GitHub head comparison |
| 6 | Configuration integrity | preregistrations hash to the values recorded in results and in the signed grant; frozen HDA-1 sources hash to their frozen values |
| 7 | Seed accounting | RSI-SO-1 arms ran exactly the preregistered seeds; Stream V2 confirmatory seeds disjoint from development seeds |
| 8–9 | Raw completeness, exclusions | every lineage, generation and replicate present; published "no missing data" claims recounted |
| 10–11 | Statistics and agreement | Stage 14 collapse table, Stage 14 library counterfactual, Stage 13 G1/P1/R1, RSI-SO-1, all 18 Stream V2 comparisons, recomputed from raw rows and compared with the published numbers |
| 12–13 | Traceability, protocol | claim-registry validation; every protocol threshold the kit uses is re-read from the evidence |
| 14 | Lineage, ledger, signatures | Stage 13 Ed25519 grant (own RFC 8032 code), hash-chained ledger, 1,792 checkpoint commitments and predecessor links |
| 15 | Negative controls | 18 deliberate attacks, run as part of `--all` (`docs/NEGATIVE_CONTROLS.md`) |
| 16–17 | Contradictions, unsupported claims | public status lines; verdicts not derivable from their own preregistration; rerun instructions that point at missing files; claims not recomputed |
| 18–19 | Reports | JSON and Markdown |

Outcome words in the reports:
- **VERIFIED:** the check passed.
- **FAILED:** an integrity failure, or a published number that does not follow from the data.
- **FLAGGED:** a scientific finding or contradiction, not an integrity failure.
- **UNAVAILABLE:** the check could not run. It is reported, never skipped silently.

## What a clean run means, and does not mean

- **It means:** the pinned evidence is byte-for-byte what was published; its records are internally consistent; and the listed published statistics follow arithmetically from the raw rows.
- **It does not mean** that any RSI mechanism works, that the experiments were well designed, that the raw rows were generated honestly, or that anything was replicated.
- **Verification levels.** The kit can award at most L2 ("published calculation independently reproduced"). L3, L4 and L5 need people, fresh experiments and independent groups. **No claim has L3, L4 or L5.**
- **Scope.** The kit covers only 2 of the cainstudio account's 1,030 public repositories. The rest are listed by name in `registry/not_audited_repositories.json` and are **not audited**.

## Current findings (from the run recorded in `docs/BENCHMARK.md`)

- **0 integrity failures** in the pinned scope.
- **Every recomputed published number agrees** with the raw rows.
- **5 flagged findings:**
  1. Stage 13's freeze-time manifest still lists `STAGE_13_STATUS.md`, which was edited twice after the freeze. The listed hash is stale. Frozen code and the preregistration are unchanged.
  2. The HDA repository's `reproduce.sh` does not work for outsiders: it uses a private default path, calls a missing verifier and names the wrong script directory (corrected locations in `docs/REPLICATE.md`).
  3. RSI-SO-1's published verdict, "SECOND_ORDER_RSI_PARTIALLY_SUPPORTED", does not follow from its own preregistered rule. The SUPPORTED conditions fail (mean +0.020 < 0.04; CI lower bound −0.025), and "PARTIAL" is undefined. It also conflicts with the programme status SECOND-ORDER RSI: NOT SUPPORTED.
  4. The HDA repository README credits named parties with "external verification". The kit cannot verify this, and it is not replication under the L5 definition.
  5. Ten registered claims are integrity-only (L1): their published calculations are not recomputed (`docs/NOT_INDEPENDENTLY_REPRODUCIBLE.md`).

## How to challenge it

- Change any evidence byte or registry value and re-run: see what is caught and what is not.
- Replace `ia_stats.py` with your own statistics, or check its numbers against R or SciPy.
- Report disagreements wherever you like. You need no permission. If you send them to the project, the project's rule is that they are published unedited and the authors cannot close them unilaterally (`experiments/stage_16_review/reviewer_recruitment/REVIEWER_RESPONSE_TEMPLATE.md`).

Documents:
- `docs/CLAIM_REGISTRY.md`
- `docs/DEPENDENCY_MAP.md`
- `docs/NOT_INDEPENDENTLY_REPRODUCIBLE.md`
- `docs/EVIDENCE_SCHEMAS.md`
- `docs/NEGATIVE_CONTROLS.md`
- `docs/BENCHMARK.md`
- `docs/REPLICATE.md`

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**
