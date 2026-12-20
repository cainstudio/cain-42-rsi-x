# Publish Bundle (Local Only — NO PUSH PERFORMED)

## Contents
- `rsix_evolution_2026-12-20.tar.gz` — evidence/code package (source + tests + decisions + manifest + report)
- `SHA256SUMS.txt` — sha256 of tarball
- `manifest.json` — internal artifact manifest (SHA-256 for each file in package)

## Package SHA-256
- `rsix_evolution_2026-12-20.tar.gz`: `1fc676fdb71a0ccd7ec2589df6b964454c85c970a9d025e28985140e7bd1b3ae` (17345 bytes)

## What this bundle contains
- Promotion gate v2 (fail-closed) + tests (19/19 PASS)
- Gate improver (deterministic, generation-tracked) + tests (10/10 PASS)
- Evidence verifier (manifest hash check) — manifest OK (n=17)
- LIB-1 retro gate decision (REJECT on real evidence; matches known findings)
- pgate1 pilot screen decisions (all REJECT; dev-pilot n=10, not confirmatory)
- Baseline inventory + PGATE-1 confirmatory prereg draft (DRAFT, not frozen)
- Report with limitations

## What this bundle does NOT claim
- No AGI/RSI/second-order improvement established.
- No independent replication.
- No confirmatory PGATE-1 promotion.
- No LSD implementation (protected/missing locally).

## Security / IP rules (must follow)
- Do NOT use the previously exposed/compromised token or any token shared in chat.
- Use a newly rotated, least-privilege credential via an approved secure mechanism outside this conversation (local git credential helper / gh auth on your machine / CI secret).
- Do NOT publish to LSD or any protected/no-license repo without explicit owner authorization + legal/distribution review.
- Verify remote state after push; do not claim publication until remote confirms.

## Suggested local publish steps (run yourself, securely)
Choose an authorized target repo/branch (example placeholder only):

```sh
# 1) Verify bundle integrity
cd /root/la-rsix-2026-12-18/30_new_evidence/rsix_evolution_2026-12-20/PUBLISH_BUNDLE
sha256sum -c SHA256SUMS.txt

# 2) Extract into an authorized local clone (example)
# git clone <AUTHORIZED_REPO_SSH_OR_HTTPS> /tmp/target-repo
# cd /tmp/target-repo
# git checkout -b research/rsix-pgate-v2-evidence-2026-12-20

mkdir -p evidence/rsix_evolution_2026-12-20
tar -xzf /root/la-rsix-2026-12-18/30_new_evidence/rsix_evolution_2026-12-20/PUBLISH_BUNDLE/rsix_evolution_2026-12-20.tar.gz -C evidence/

# 3) Run tests before commit
python3 -I -B evidence/rsix_evolution_2026-12-20/code/test_promotion_gate_v2.py
python3 -I -B evidence/rsix_evolution_2026-12-20/code/test_gate_improver.py
python3 -I -B evidence/rsix_evolution_2026-12-20/code/verify_evidence.py evidence/rsix_evolution_2026-12-20/evidence/manifests/manifest.json

# 4) Commit (no secrets)
git add evidence/rsix_evolution_2026-12-20
git commit -m "rsix: add fail-closed promotion gate v2 + LIB-1/pgate1 pilot evidence (local verified)"

# 5) Push using YOUR securely handled rotated credential (outside chat)
# git push -u origin research/rsix-pgate-v2-evidence-2026-12-20

# 6) Verify remote (read-only confirmation)
# git ls-remote --heads origin research/rsix-pgate-v2-evidence-2026-12-20
# then share the resulting commit hash/URL (no secrets) for verification
```

## Suggested PR title/body (draft)
Title: `RSI-X: fail-closed promotion gate v2 + LIB-1/pgate1 pilot evidence (local verified)`

Body should include:
- Baseline refs: LIB-1 `d5005f4` (la-lib1-90ab58), pgate1 `d5005f4` (la-pgate1-90ab58)
- What changed: gate v2 + gate improver + manifest verifier + decisions
- Test results: 19/19, 10/10, 10/10, manifest OK
- Key result: LIB-1 retro REJECT (expected); pgate1 pilot all REJECT (screen)
- Limitations: no confirmatory promotion, no LSD, no RSI claim
- Repro commands and SHA256SUMS
