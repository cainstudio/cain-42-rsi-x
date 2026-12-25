# Corrections to earlier Stage 20 records

Dated records are left as they were published. The registries in use are corrected here, and each corrected claim says so.

| Where | Error | Correction |
|---|---|---|
| `evidence/claim_registry.json`, claims C-001 and C-003 | Cite commit `7cc90e422f457809d90f412ef5923f671a800ec0`, which does not exist | Now `304c6e0bbe0bea6692cedfe88f7a54e5c2112a97`. The commit that was meant is `7cc90e49c95291f5cc4c564ccf2f785e3c3f3795` |
| Same file, claims C-005, C-008, C-009, C-013, C-014 | The cited commit does not contain that version of the file | Now cite commits that do |
| Same file at `4030145`, claims C-010 to C-012 | The new hash is not the README's hash at the cited commit | The earlier, correct commit and hash are kept |
| `evidence/investor_evidence_manifest.json` | A placeholder instead of a commit, and two wrong commits | Corrected. `SAME_COMMIT` means: published together with this manifest |
| `evidence/GITHUB_WIDE_PUBLICATION_REPORT.md`, `evidence/baseline_inventory_2026-12-25.json`, `evidence/github_wide_publication_ledger_2026-12-25_increment.json` | Cite `4bdea264c1eb0a4d283949f3e1f0c8db1fcb2a7e`, which does not exist | Read `4bdea264adc3bfad0a2e7b965a0b6d9e672cc1a1`. Files left unchanged |
| Same ledger | Final commit and CI marked as pending; times of 00:00:00Z are placeholders | Final commit `304c6e0`; [CI runs](STAGE20_27_PUBLICATION_REPORT.md) |
| Stage 20.27 package at `4030145` | `evidence_manifest.json` lists its own hash and the inventory's hash; both are wrong. `PUBLIC_EVIDENCE_RELEASE.md` cites the nonexistent `7cc90e42...` | Replaced by [`evidence_inventory.json`](evidence_inventory.json), which leaves itself out. The checkpoint files are the same, in folders that name their source |
| Same package | Marks all Stage 20.26 tests as confirmed by CI | The CI at that commit did not run `tests/authorization` |
| `quick_verify.sh` and `release-evidence.yml` | Pinned an older manifest digest, so `quick_verify.sh` failed at `304c6e0` | Pin updated |
| `evidence/validate_registry.py` | Accepted any 40 hexadecimal characters as a commit | Now reads the file at the cited commit |
| `GOVERNANCE_MODEL.md`, `SECURITY_CONTROLS.md`, `SECURITY_THREAT_MODEL.md`, `LIMITATIONS.md` | Say that no authorization object or replay ledger exists | Updated for Stage 20.26 |
| Published text on Stage 20.26 | Calls automatic approval an explicit opt-in | `run_generation` issues its own approvals by default |
| `STAGE20_30_FINAL_REPORT.md` | Names `96d2dab` as Stage 20.29; that commit does not exist | Stage 20.29 is `7ee676c03791923e71e8970815bcec493a7cf25b` |
| Same report and `STAGE20_30_ENTRYPOINT_INVENTORY.md` | Describe the adoption hook as working in the real path | A default run stopped at that hook until Stage 20.31; see [the present inventory](STAGE20_31_ENTRYPOINT_INVENTORY.md) |

`EVIDENCE_MANIFEST.sha256` belongs to the audited `main` release and does not describe this branch.
