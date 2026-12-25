# CAIN-42 Evidence Registry (Baseline + Planning Artifacts)

**Date:** 2026-12-25  
**Scope:** Local workspace inspection only. This registry does not assert independent verification beyond cited records.

## Evidence items

| Evidence ID | Type | Location | What it supports | Integrity signal | Status |
|---|---|---|---|---|---|
| E-001 | Local baseline repo | `/root/cain42_audit3/cain-42-rsi-x` (HEAD e49e58dd) | Public RSI-X baseline code/artifacts at audited commit | git commit hash | VERIFIED present locally |
| E-002 | Later local worktree | `/root/cain-42-rsi-x-4f4` (HEAD 1057006, dirty) | Governance code observed (static) | git HEAD + dirty note | PRESENT, NOT CLEAN/AUDITED |
| E-003 | Scan 10 certification record | `/root/cain42_evidence/CERTIFICATION.json` | C1/C2 certified; C3/Overall not certified; non-claims | JSON record in workspace | VERIFIED present locally (record) |
| E-004 | Scan 10 report text | `/root/cain42_evidence/GROKBOT_SCAN_10_REPORT_AS_PASTED.txt` | Pasted report content | file hash can be computed | PRESENT |
| E-005 | Baseline audit (this session) | `/tmp/opencode/cain42_supreme/CAIN42_SUPREME_BASELINE_AUDIT.md` | Read-only findings | SHA-256 in manifest | GENERATED |
| E-006 | Governance standard draft | `/tmp/opencode/cain42_supreme/CAIN42_GOVERNED_RSI_STANDARD.md` | Spec/proposed controls | SHA-256 | GENERATED (planning) |
| E-007 | Threat model draft | `/tmp/opencode/cain42_supreme/CAIN42_GOVERNED_RSI_THREAT_MODEL.md` | Threats/trust boundaries | SHA-256 | GENERATED (planning) |
| E-008 | Adversarial test plan | `/tmp/opencode/cain42_supreme/CAIN42_SUPREME_ADVERSARIAL_TEST_PLAN.md` | Test plan | SHA-256 | GENERATED (planning) |
| E-009 | Scientific validation standard | `/tmp/opencode/cain42_supreme/CAIN42_RSI_SCIENTIFIC_VALIDATION_STANDARD.md` | RSI claim rules | SHA-256 | GENERATED (planning) |
| E-010 | Prior-art audit (prelim) | `/tmp/opencode/cain42_supreme/CAIN42_PRIOR_ART_AND_NOVELTY_AUDIT.md` | Novelty audit method + preliminary status | SHA-256 | GENERATED (preliminary) |
| E-011 | Claim registry | `/tmp/opencode/cain42_supreme/CAIN42_CLAIM_REGISTRY.json` | Claim statuses | SHA-256 | GENERATED |
| E-012 | Trust assumptions | `/tmp/opencode/cain42_supreme/CAIN42_TRUST_ASSUMPTIONS.md` | Assumptions | SHA-256 | GENERATED |
| E-013 | Limitations/negative results | `/tmp/opencode/cain42_supreme/CAIN42_LIMITATIONS_AND_NEGATIVE_RESULTS.md` | Negative results preserved | SHA-256 | GENERATED |
| E-014 | External replication guide | `/tmp/opencode/cain42_supreme/CAIN42_EXTERNAL_REPLICATION_GUIDE.md` | How to reproduce/verify | SHA-256 | GENERATED |

## Evidence gaps

- Stage 20.36 commit object (`cf4a0939...`) not readable locally.
- No dynamic test execution logs from this session.
- No independent key-custody/witness/CI/deployment evidence.
- No prior-art search citations (preliminary only).
- No MCPGate/ClawX implementation source inspected in this workspace.
