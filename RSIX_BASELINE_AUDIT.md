# RSIX Baseline Audit

**Date:** 2026-12-19  
**Auditor action:** local audit of published repo + local package verification (not independent external replication).

## Scope audited
- Published repo: `https://github.com/cainstudio/cain-42-rsi-x` (branch `main`, commit `4d443f380f23ded0d206a48cffe9a691cac7385f`).
- Local source package: `/root/RSI-X`.
- G0–G10 generation snapshots, reports, preregistrations, 99 experiment JSON files, invention provenance, PS1 objective-repair, verifier/tamper tests, GitHub Actions.

## Verified facts
- Remote commit/branch verified by git clone and GitHub API: `main` @ `4d443f38...`.
- Offline verifier passes on published clone: 65 checks, 0 errors.
- Offline verifier passes on local `/root/RSI-X`: 65 checks, 0 errors.
- Tamper tests pass on local `/root/RSI-X`: 3/3 detections (summary, lineage, missing invention).
- GitHub Actions workflow `verify-evidence` exists and latest run is `completed/success` (run 50415748901).
- G0–G10 snapshots present with config/mechanism/policy/candidates/evaluation/lineage/invented artifacts.
- Invention provenance present; 11 total invention candidates recorded, 1 adopted as generation mechanism (per provenance file).
- Second-order confirmatory (30 episodes) result is inconclusive: delta +0.00525, 95% CI [-0.02055, 0.03087], p=0.332.
- Plateau observed after G1; small G10 gain; G10-G5 +0.00748 on sealed original suite.
- PS1 objective-repair is exploratory and separate from RSI-X campaign; requested historical commit `978e648` not found in local `/root/cain-repo.git`.

## Discrepancies / integrity notes
- No evidence-manifest inconsistency detected by verifier.
- Status claims in README/status.json match measured artifacts sampled (G0/G5/G10, second-order, transfer, control).
- `run_campaign2.py` mutates campaign artifacts by design; publication/repro instructions warn against rerunning for verification.
- Independent external replications = 0 (documented).

## Not verified
- No independent external reproduction executed.
- No real-world benchmark transfer; only synthetic task families.
- No statistically supported second-order RSI.
- No sustained compounding demonstration.

## Conclusion
Baseline is internally consistent and locally verifiable. Scientific claims above "experimental/partial/inconclusive" are not supported by the existing evidence.
