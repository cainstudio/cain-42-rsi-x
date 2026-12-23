#!/bin/sh
# CAIN-42 independent audit: one command. Downloads the public evidence anonymously and audits it.
# Needs: python3 (3.10+) and git. No account, no token, no installs. About 30 s plus an 11 MB download.
set -eu
cd "$(dirname "$0")"
# Set KIT_COMMIT to the full commit id you were given (from outside this repository) to anchor the kit version.
# Set AUDIT_OFFLINE=1 to forbid any download: missing evidence is then an error instead of being fetched again.
if [ "${AUDIT_OFFLINE:-0}" = 1 ]; then FETCH=; else FETCH=--fetch; fi
exec python3 -I -B independent_audit.py --all $FETCH ${KIT_COMMIT:+--expect-commit "$KIT_COMMIT"} --evidence "${1:-evidence}" --out "${2:-audit_output}"
