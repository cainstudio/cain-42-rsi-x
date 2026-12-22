#!/bin/sh
# CAIN-42 independent audit kit: download the public evidence anonymously (no account, no credentials).
# Usage: sh fetch_evidence.sh [DIR]   (default ./evidence). Requires git. About 100-200 MB.
set -eu
D="${1:-evidence}"; mkdir -p "$D"
export GIT_TERMINAL_PROMPT=0 GIT_CONFIG_NOSYSTEM=1
for r in cain-42-rsi-x cain42-hda1-stream-v2-rsi-evidence; do
  if [ -d "$D/$r/.git" ]; then git -C "$D/$r" -c credential.helper= fetch -q --all; else
  git -c credential.helper= clone -q --no-checkout "https://github.com/cainstudio/$r.git" "$D/$r"; fi
done
echo "evidence in $D; now run: python3 independent_audit.py --all --evidence $D"
