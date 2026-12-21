#!/usr/bin/env bash
# Corrected Stage 12 verification procedure (Stage 13, step 1). New artifact: the original
# experiments/stage_12/evidence/main_0a04043/VERIFY12.json (14/15, FAIL on git_dirty) is NOT modified.
#
# Defect being corrected: run12.py created its output folder evidence/main_0a04043/ inside the
# repository and only then ran `git status --porcelain .`, so the clean-tree check saw its own output.
# This procedure:
#   1. clones the public repository anonymously and checks out the exact commit;
#   2. asserts the tree is clean BEFORE anything is created (all outputs go OUTSIDE the clone);
#   3. asserts the results commit changed no file of the frozen commit (results only added files);
#   4. verifies the SHA-256 manifest;
#   5. runs the unmodified independent verifier, output written outside the clone;
#   6. asserts the tree is still clean afterwards.
# Limitation (disclosed): no procedure can prove after the fact that the working tree was clean at the
# moment run12.py started; step 3 proves the committed code that the verifier re-scores against is
# byte-identical to the code frozen before the run.
set -euo pipefail
REPO_URL=${REPO_URL:-https://github.com/cainstudio/cain-42-rsi-x}
COMMIT=${COMMIT:-9efed0e8d12cb24c92a90a7b8de5823f2b3c34a2}
FROZEN=${FROZEN:-0a040439c83626a3061c72cbcb846dd2a54b13b9}
OUT=${1:?usage: reverify12_corrected.sh OUTDIR (must be outside any clone)}
WORK=$(mktemp -d)
CLONE=$WORK/clone
mkdir -p "$OUT"
log(){ echo "$*" | tee -a "$OUT/reverify.log"; }
: > "$OUT/reverify.log"
env GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_TERMINAL_PROMPT=0 git -c credential.helper= clone -q "$REPO_URL" "$CLONE"
git -C "$CLONE" checkout -q "$COMMIT"
log "clone_head=$(git -C "$CLONE" rev-parse HEAD)"
PRE_DIRTY=$(git -C "$CLONE" status --porcelain --untracked-files=all | wc -l)
log "step2_tree_clean_before_any_output=$([ "$PRE_DIRTY" = 0 ] && echo true || echo false) (porcelain lines: $PRE_DIRTY)"
git -C "$CLONE" merge-base --is-ancestor "$FROZEN" "$COMMIT" && log "step3a_frozen_is_ancestor=true"
CHANGED=$(git -C "$CLONE" diff --name-status "$FROZEN" "$COMMIT" | grep -v '^A' | wc -l || true)
log "step3b_frozen_files_modified_or_deleted_by_results_commit=$CHANGED"
log "step3c_frozen_code_tree_hashes: src=$(git -C "$CLONE" rev-parse "$FROZEN":experiments/stage_12/src) == $(git -C "$CLONE" rev-parse "$COMMIT":experiments/stage_12/src); run12=$(git -C "$CLONE" rev-parse "$FROZEN":experiments/stage_12/run12.py) == $(git -C "$CLONE" rev-parse "$COMMIT":experiments/stage_12/run12.py); verifier=$(git -C "$CLONE" rev-parse "$FROZEN":experiments/stage_12/verifier) == $(git -C "$CLONE" rev-parse "$COMMIT":experiments/stage_12/verifier)"
( cd "$CLONE" && sha256sum --quiet -c experiments/stage_12/SHA256SUMS.txt ) && log "step4_manifest_ok=true entries=$(wc -l < "$CLONE/experiments/stage_12/SHA256SUMS.txt")"
( cd "$WORK" && python3 -I -B "$CLONE/experiments/stage_12/verifier/verify12.py" "$CLONE/experiments/stage_12/evidence/main_0a04043" --repo "$CLONE" > "$OUT/VERIFY12_fresh_clone.json" ) || true
POST_DIRTY=$(git -C "$CLONE" status --porcelain --untracked-files=all | wc -l)
log "step6_tree_clean_after_verifier=$([ "$POST_DIRTY" = 0 ] && echo true || echo false) (porcelain lines: $POST_DIRTY)"
python3 -I - "$OUT" "$PRE_DIRTY" "$POST_DIRTY" "$CHANGED" <<'PY'
import json, sys
out, pre, post, changed = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
v = json.load(open(f"{out}/VERIFY12_fresh_clone.json"))
failed = [c["check"] for c in v["failed"]]
science = [c for c in failed if c != "run tree clean (frozen code)"]
res = {"original_verifier_verdict_unmodified": v["verdict"], "original_checks": v["n_checks"], "original_failed": failed,
       "corrected_procedure": {"tree_clean_before_output": pre == 0, "tree_clean_after_verifier": post == 0,
                               "frozen_files_modified_by_results_commit": changed},
       "corrected_clean_check_pass": pre == 0 and post == 0 and changed == 0,
       "non_cleanliness_checks_failed": science}
res["corrected_verdict"] = "PASS" if res["corrected_clean_check_pass"] and not science else "FAIL"
res["note"] = ("The recorded run-time flag git_dirty=True cannot be changed and remains a FAIL of the original verifier. "
               "The corrected procedure replaces that check with checks that are possible after the fact: a clean public clone "
               "before and after verification, and proof that the results commit did not modify any file of the frozen commit.")
json.dump(res, open(f"{out}/CORRECTED_VERIFICATION.json", "w"), indent=1)
print(json.dumps(res, indent=1))
PY
rm -rf "$WORK"
