#!/usr/bin/env bash
# Stage 10.14 evidence campaign. Run as root.
#   ./run_campaign14.sh <commit> <campaign-name>          evidence (frozen git archive of <commit>)
#   ./run_campaign14.sh DEV <campaign-name>               development only (worktree; never publishable)
# Every script runs FROM THE FROZEN CODE EXPORT, so the supervisor, broker, governor,
# verifier and tamper tests that produce the evidence are exactly the committed ones.
set -uo pipefail
COMMIT="$1"; CAMP="$2"
REPO="$(cd "$(dirname "$0")/../../.." && pwd)"
BASE="${CAIN42_S1014_BASE:-/srv/cain42-stage10_14}"
ROOT="$BASE/campaigns/$CAMP"
[ "$(id -u)" = 0 ] || { echo "must run as root"; exit 2; }
[ -e "$ROOT" ] && { echo "campaign $ROOT exists; refusing to overwrite"; exit 2; }
mkdir -p "$ROOT"
if [ "$COMMIT" = DEV ]; then
  DEVFLAG=--dev
  CODE="$BASE/code/DEV-$CAMP"
  python3 -c "import sys; sys.path.insert(0,'$REPO/experiments/governed_rsi_42/stage_10_14/harness'); import sup14; sup14.prepare_code_dev_worktree('$CAMP')"
else
  DEVFLAG=
  COMMIT="$(git -C "$REPO" rev-parse --verify "$COMMIT^{commit}")" || exit 2
  CODE="$BASE/code/$COMMIT"
  python3 -c "import sys; sys.path.insert(0,'$REPO/experiments/governed_rsi_42/stage_10_14/harness'); import sup14; sup14.prepare_code('$COMMIT')"
fi
H="$CODE/experiments/governed_rsi_42/stage_10_14"
cd "$H/harness" || exit 2

{
  echo "commit=$COMMIT camp=$CAMP code=$CODE start=$(date -u +%FT%TZ)"
  uname -a; python3 --version; python3 -c "import cryptography; print('cryptography', cryptography.__version__)"; sqlite3 --version 2>/dev/null || python3 -c "import sqlite3; print('sqlite', sqlite3.sqlite_version)"
  setpriv --version; cat /proc/sys/kernel/yama/ptrace_scope | sed 's/^/ptrace_scope=/'
} > "$ROOT/environment.txt" 2>&1
python3 adv14.py --commit "$COMMIT" --campaign "$CAMP" $DEVFLAG ${ONLY:+--only $ONLY} 2>&1 | tee "$ROOT/adversarial.log"
ADV=${PIPESTATUS[0]}
if [ -z "${ONLY:-}" ]; then
  python3 crash14.py --commit "$COMMIT" --campaign "$CAMP" --runs 3 $DEVFLAG 2>&1 | tee "$ROOT/crash_restart.log"
  CR=${PIPESTATUS[0]}
  E="$ROOT/export"
  python3 -I "$H/verifier/tamper14.py" --complete "$E/crash_restart/run1" --quarantine "$E/adversarial/A11" \
      --failclosed "$E/adversarial/A15b" --trusted-keys "$E/TRUSTED_KEYS.json" --out "$ROOT/tamper_results.json" 2>&1 | tee "$ROOT/tamper.log"
  TA=${PIPESTATUS[0]}
else
  CR=skip; TA=skip
fi
echo "adversarial_rc=$ADV crash_rc=$CR tamper_rc=$TA end=$(date -u +%FT%TZ)" | tee "$ROOT/SUMMARY.txt"
