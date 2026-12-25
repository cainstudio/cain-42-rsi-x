#!/usr/bin/env bash
set -u
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"
umask 077
# First: are these the published files? Nothing else from this folder runs unless they are.
#   bash quick_verify.sh                      asks GitHub for the current commit
#   bash quick_verify.sh --commit <full id>   uses an id you obtained elsewhere (--expected-commit is the same)
#   --expected-manifest-sha256 <hex>          also compares verification/SHA256SUMS.txt with a digest you obtained elsewhere
pin=b4aa016e0c80c2acab172d32885ae599461e43bc52e9fa27056d277d98e1bdc6
args=(); while [ $# -gt 0 ]; do
  if [ "$1" = --expected-manifest-sha256 ]; then pin=${2:-missing}; shift; [ $# -gt 0 ] && shift; else args+=("$1"); shift; fi
done
python3 -I -B verification/authenticate.py --root . ${args[@]+"${args[@]}"}; auth=$?
if [ $auth -eq 3 ]; then echo "VERDICT=INCOMPLETE (authenticity not checked; no other check was run)"; exit 3; fi
if [ $auth -ne 0 ]; then echo "VERDICT=FAIL (these are not the published files; no other check was run)"; exit 1; fi
logs=$(mktemp -d "${TMPDIR:-/tmp}/cain-quick-verify.XXXXXXXX") || exit 1
start_ns=$(date +%s%N)
pass=0; fail=0; notrun=0
results=()
run_check(){
  local name="$1"; shift
  local t0=$(date +%s%N)
  if "$@" >"$logs/${name}.out" 2>&1; then
    local t1=$(date +%s%N); local ms=$(( (t1-t0)/1000000 ))
    results+=("PASS  ${name} (${ms}ms)"); pass=$((pass+1))
  else
    local rc=$?; local t1=$(date +%s%N); local ms=$(( (t1-t0)/1000000 ))
    results+=("FAIL  ${name} rc=${rc} (${ms}ms) see $logs/${name}.out"); fail=$((fail+1))
  fi
}
run_check "pinned_release" python3 -B verification/verify_release.py --root . \
  --manifest-sha256 "$pin"
run_check "offline_verifier" python3 -B verification/offline_verifier.py --root .
run_check "tamper_test" python3 -B verification/tamper_tests/tamper_test.py --root .
run_check "independent_recompute_protocol" python3 -B experiments/higher_order_protocol_2026-12-20/independent_eval.py
end_ns=$(date +%s%N); total_ms=$(( (end_ns-start_ns)/1000000 ))
echo "CAIN-42 RSI-X QUICK VERIFY"
echo "repo=$ROOT"
echo "commit=$(git rev-parse HEAD 2>/dev/null || echo unknown)"
echo "python=$(python3 --version 2>&1)"
echo "logs=$logs"
echo "elapsed_ms=${total_ms}"
for r in "${results[@]}"; do echo "$r"; done
echo "summary: PASS=${pass} FAIL=${fail} NOT_RUN=${notrun}"
if [ $fail -eq 0 ]; then echo "VERDICT=PASS (specific checks only; NOT scientific validation; NOT external replication)"; exit 0; fi
echo "VERDICT=FAIL"; exit 1
