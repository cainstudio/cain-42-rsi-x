#!/usr/bin/env bash
# PROPOSED for cainstudio/cain42-hda1-stream-v2-rsi-evidence (Stage 18 handoff; NOT applied; needs the owner's authorization).
# Portable replacement for the hash-locked CAIN_REPRODUCTION_PACKAGE/reproduce.sh, which stays unchanged.
# Usage, from a fresh clone:   bash REPRODUCE_PORTABLE.sh [--replay]
#   default : offline integrity verification only (seconds; no network)
#   --replay: also re-executes RSI-SO-1 on its FROZEN preregistered seeds and compares all 160 rows (about 80 s on 4 cores).
#             This re-runs CAIN's own code: it is a replay by anyone, not an independent reproduction.
# Never run src/cain_hda2_rsi/second_order_rsi.py directly to "reproduce": as published it fetches a NEW drand beacon,
# draws NEW seeds, OVERWRITES the frozen preregistration, contacts two RFC-3161 services and runs a NEW experiment.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MISSION="$ROOT/CAIN42_HDA1_RSI_MISSION_2026-12-11"
echo '[1/3] Package verifier via VERIFY.py (checks the verifier hash, then runs it with explicit paths; no server path)'
python3 -I -B "$ROOT/VERIFY.py"
echo '[2/3] HDA-1 frozen record: its verifier and raw rows are in cainstudio/cain-42-rsi-mission-2026-12-12'
echo '      (code/hda/verify_hda1_offline.py, artifacts_hda/); run "python3 -I VERIFY.py" in a clone of that repository.'
if [[ "${1:-}" == "--replay" ]]; then
  echo '[3/3] Frozen-seed replay of RSI-SO-1 (portability patch applied to a temporary copy only)'
  WORK="$(mktemp -d)"
  python3 -I -B "$ROOT/tools/replay_rsi_so1.py" --hda "$ROOT" --work "$WORK"
else
  echo '[3/3] Skipped frozen-seed replay (add --replay).'
fi
