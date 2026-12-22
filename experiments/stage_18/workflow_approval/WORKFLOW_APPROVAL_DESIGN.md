# Single workflow-approval manifest

REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

**Authority: project-controlled governance.**
- Entries are added on the project owner's explicit instruction and committed by the authoring AI system.
- This is **not** independent approval: no independent operator or signing key exists.
- Anyone with push access to this repository could append an entry. What the design guarantees is that such an entry is **visible, chained, append-only and tied to a commit on main**, not that it was independently approved.

## What changed from Stage 17

In Stage 17 the approved workflow blob `fb35c5b` was typed into three places:
- the audit kit;
- `verify17.py`;
- the diagnosis check.

In Stage 18 it lives in one file, `independent_audit/registry/workflow_approvals.json`. Three separately written validators read it:

| Validator | Reads git through |
|---|---|
| audit kit `ia_workflow.py` (check C20) | the kit's own re-hashing object store |
| `workflow_approval/protected_refs_check_v2.py` | git plumbing |
| `verify18.py` | git plumbing, separate code |

None of them embeds the hash; `verify18` checks this by searching their source. The only trusted constant is the **genesis anchor**: entry 1 must equal the `PINNED_EXTRA` value in `verify17.py` at the Stage 17 head `dd2822c`, read from git history.

The historical branches (Stage 17 kit, `verify17.py`, diagnosis `a014527`) are **not modified**; they keep their own pins.

## Rules (fail closed)

1. Versions run 1..n. Each entry's SHA-256 is computed over its canonical JSON, and each entry links to the previous one.
2. An APPROVED entry's `approval_commit` must be in main's history and contain the path at exactly `git_blob`, and `sha256` must match the blob.
3. The newest entry per path decides:
   - APPROVED means main holds exactly that blob;
   - REVOKED means the file must be absent.
4. Any other workflow file on main fails, as does a pre-existing `verify.yml` that changed.
5. Append-only: every earlier committed version of the manifest must be a prefix of the current one.
6. A rollback is a new entry.
7. A missing, malformed, stale or rewritten manifest fails.
8. `independent_approval: true` or a signature fails, because no independent key exists to verify them.
9. The manifest cannot approve itself: it lives on the Stage 18 branch, and an approval only counts if its commit is on main.

## Scenarios: `test_workflow_approvals.py`, 18/18 as expected under all three validators

The scenarios cover:
- legitimate upgrade;
- unauthorized upgrade;
- correct rollback;
- rollback by deleting history;
- two kinds of substitution;
- replay;
- stale, missing and malformed manifests;
- a forged independent signature;
- an extra workflow;
- an approval from a side branch;
- a changed baseline workflow;
- revocation and its two failure modes.

Results: `WORKFLOW_SCENARIO_RESULTS.json`.

## Future change procedure (needs the owner's instruction each time)

1. Commit the new workflow to main. Until step 2 is published, every validator reports main as **not approved**: it fails closed.
2. Append an entry (version n+1, approval commit = that main commit) on the Stage 18 (or later) branch and publish it.
3. If an independent operator ever exists, their signature becomes required and `independent_approval` may become true.
