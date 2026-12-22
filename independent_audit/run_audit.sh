#!/bin/sh
# CAIN-42 independent audit: one command. Downloads the public evidence anonymously and audits it.
# Needs: python3 (3.10+) and git. No account, no token, no installs. About 30 s plus an 11 MB download.
set -eu
cd "$(dirname "$0")"
exec python3 -I -B independent_audit.py --all --fetch --evidence "${1:-evidence}" --out "${2:-audit_output}"
