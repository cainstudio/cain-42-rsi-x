# Known Limitations

- External cryptographic anchor/signature: NOT ESTABLISHED.
- GitHub publication/push from this working copy: NOT PERFORMED (not a git repo).
- Independent external security audit of this branch (`audit/stage20.14-local-hardening`): NOT PERFORMED.
- Grokbot Scan 10 (2026-12-24, external AI auditor) audited `cain-42-rsi-x` `main@e49e58dd...` (C1 reproducibility CERTIFIED, C2 evidence/release integrity CERTIFIED, A1/A2/A3 PASS, A4/A5 QUALIFIED, C3 NOT CERTIFIED, Overall NOT CERTIFIED). This branch is NOT covered. Signatures NOT VERIFIED BY CAIN (archive not received as of 2026-12-24). See `evidence/GROKBOT_SCAN_10_ATTESTATION.md`.
- Scientific RSI/AGI/Level E: NOT ESTABLISHED.
- Independent external scientific replications: 0.
- Tasks are synthetic/small-scale; grammar/evaluator human-authored.
- Sandbox is defense-in-depth, not formally verified; no seccomp profile; no separate unprivileged user identity.
- bwrap fallback path would be weaker if bwrap unavailable (not the case in observed env).
- Full 40+ adversarial case suite with per-case evidence bundles/CI gates: NOT COMPLETED.
