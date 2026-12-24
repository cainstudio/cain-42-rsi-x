# RSI-X public claim registry

The inventory is a historical projection, not a launch authority or a current-release dashboard. A claim binds a canonical repository, exact commit, blob path, blob ID, SHA-256, JSON value, confidence level and limitation. The builder reads the actual Git objects, not a working-tree file or branch-head number. It rejects missing objects, values, malformed records, disclosure changes and hash failures. This version admits only three explicitly reviewed public claims from the Stage 20.11 review; allowing a new artifact or raising a claim level requires a separately reviewed registry version.

L0 is documented, L1 source inspected, L2 locally verified, L3 clean-checkout reproduction of the specific claim, L4 independent technical verification, and L5 independent scientific replication. The current schema intentionally disallows levels above L2. Reproducing the **snapshot assembly** does not raise the level of any source claim. GitHub commit identity and checksums are not an independent attestation.

```sh
git fetch --no-tags origin refs/heads/stage20-11-recovery-review:refs/remotes/origin/stage20-11-recovery-review
observed=$(git rev-parse refs/remotes/origin/stage20-11-recovery-review)
python3 -IB verification/evidence_registry/build_snapshot.py --observed-source "$observed" --require-current
```

The investor-facing repo discovered by metadata is `cainstudio/CAIN-42-INVESTOR-AND-TECHNOLOGY-OVERVIEW`, inspected at `1bc14c0300d52b6d5f002f643a9366aedff9094a`. It has an `EVIDENCE.md` and `make_evidence.py`; it does not consume this feed yet. Its public homepage is declared as `https://cainstudio.online`; the GitHub Pages deployment endpoint was not available to the authenticated query. Deployment and synchronization are **not verified**.

## Consumer contract

The portal should import the validated release JSON with independently pinned snapshot and source identity, render only `verification_result.expected` as metrics, and link each tile to `evidence_url`, exact SHA and limitations. `STALE`, unavailable input, unexpected schema or a hash failure must block promotion and visibly label any previously valid historical snapshot; never silently relabel it as current. Keep the previous approved snapshot bytes and approval receipt; roll back the published pointer, not the underlying history. This version must always show `HISTORICAL_ONLY` and `production_release_authorized: false`. Neither GitHub display metadata nor a claim about a different audit can upgrade the audited scope.
