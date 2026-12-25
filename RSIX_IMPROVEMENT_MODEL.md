# RSI-X Improvement Model (actual)

## What the existing loop does
RSI-X (as implemented) is a **research harness** for bounded mechanism-discovery experiments:
- Generates candidate bandit/solver mechanisms (param + invented program forms).
- Evaluates candidates on synthetic task suites (REPAIR/MATH/CAUSAL; transfer SCHED/ROUTE).
- Uses holdout (and meta-hold for policy changes) to decide adoption.
- Records generation artifacts (`generations/G0..G5`), provenance, and offline-verifiable evidence.

## Improvement surfaces (real)
1. **Candidate generation**: param mutation/crossover + invented program templates (`improver/candidate_generation`, `improver/invention_engine`).
2. **Evaluation**: deterministic seeded task suites, per-domain metrics, failure capture, execution receipts.
3. **Selection**: adaptive selector + acceptance margin; policy mutation with equal-budget constraint.
4. **Lineage**: generation configs/manifests/lineage files preserve parent->adopted links.
5. **Verification**: offline verifier checks checksums/manifests/lineage; receipt verifier checks hash-bound execution receipts.

## Improvements made in this increment (2026-12-25)
- Hardened execution receipts with real provenance (candidate/task/policy/result hashes, isolation controls, env, commit best-effort).
- Plumbed worker security metadata into evaluator receipts.
- Strengthened receipt verifier (required fields, hash consistency, profile/controls/result checks, signature handling).
- Added adversarial/governance/isolation/receipt tests.
- Documented threat model, controls, governance gaps, and claim boundaries.

## Not established
- No evidence of open-ended autonomous RSI beyond the bounded synthetic harness.
- No proof of CAIN/MCPGate/ClawX-governed autonomous loop in this repo.
- No independent external scientific replication.
- AGI / scientific RSI / Level E: NOT ESTABLISHED.
