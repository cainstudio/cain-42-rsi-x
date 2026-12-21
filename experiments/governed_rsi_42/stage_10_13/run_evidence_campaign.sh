#!/usr/bin/env bash
# Stage 10.13 evidence campaign. Runs everything from a CLEAN committed tree and
# writes into a new directory. Exit status is non-zero if any component fails;
# each component's own exit code is recorded in CAMPAIGN_STATUS.json.
set -uo pipefail
STAGE="$(cd "$(dirname "$0")" && pwd)"
REPO="$(cd "$STAGE/../../.." && pwd)"
OUT="${1:?usage: run_evidence_campaign.sh NEW_OUTPUT_DIR}"
[ -e "$OUT" ] && { echo "output dir exists: $OUT" >&2; exit 2; }
if [ -n "$(git -C "$REPO" status --porcelain)" ]; then echo "tree not clean" >&2; exit 2; fi
mkdir -p "$OUT"; HEAD=$(git -C "$REPO" rev-parse HEAD)
declare -A RC
run() { local name=$1; shift; echo "== $name"; timeout 3600 "$@" > "$OUT/$name.log" 2>&1; RC[$name]=$?; tail -3 "$OUT/$name.log"; }
run deadlock_before_fix python3 "$STAGE/harness/deadlock_repro_before_fix.py" --archive "$STAGE/evidence/stage10_12_failure_archive" --repo "$REPO" --work "$OUT/deadlock_before_fix" --out "$OUT/deadlock_before_fix.json"
run auth_before_after python3 "$STAGE/harness/auth_rejection_before_after.py" --repo "$REPO" --work "$OUT/auth_before_after" --out "$OUT/auth_before_after.json"
run recovery_vs_replay python3 "$STAGE/harness/recovery_vs_replay_demo.py" --base "$OUT/recovery_vs_replay" --out "$OUT/recovery_vs_replay.json"
run crash_restart_x3 python3 "$STAGE/harness/crash_restart_experiment.py" --base "$OUT/crash_restart" -n 3
for i in 1 2 3; do run tamper_run$i python3 -I "$STAGE/verifier/tamper_tests.py" --run-dir "$OUT/crash_restart/run$i" --json-out "$OUT/tamper_run$i.json"; done
run negative_tests python3 "$STAGE/harness/negative_tests.py" --base "$OUT/negative_tests"
run publisher_selftest python3 "$STAGE/publish/test_publisher.py" "$OUT/publisher_selftest.json"
mkdir -p "$OUT/regressions"
for t in experiments/campaign4f10/test_auth_ledger.py experiments/campaign4f12/test_generation_promotion.py experiments/campaign4f13/tests/test_hardened.py experiments/governed_rsi_42/stage_06/tests/test_grant_ledger.py experiments/governed_rsi_42/stage_03/tests/test_guarded_lineage_write.py experiments/governed_rsi_42/stage_03/tests/test_guarded_mode_blocks_no_auth.py experiments/campaign4f10/test_protected_state_demo.py experiments/campaign4f6/test_real_runner_block.py experiments/campaign4f6/test_import_callable_block.py experiments/campaign4f3/test_execution_boundary.py; do
  n=$(echo "$t" | tr / _); (cd "$REPO" && timeout 600 python3 "$t") > "$OUT/regressions/$n.log" 2>&1; RC["reg:$t"]=$?; echo "regression rc=${RC["reg:$t"]} $t"; done
[ -z "$(git -C "$REPO" status --porcelain)" ]; RC[tree_still_clean_after_campaign]=$?
{ echo "{\"source_commit\": \"$HEAD\", \"finished_utc\": \"$(date -u +%FT%TZ)\", \"exit_codes\": {"; first=1
  for k in "${!RC[@]}"; do [ $first = 1 ] || echo ","; first=0; printf '  "%s": %s' "$k" "${RC[$k]}"; done; echo; echo "}}"; } > "$OUT/CAMPAIGN_STATUS.json"
cat "$OUT/CAMPAIGN_STATUS.json"
