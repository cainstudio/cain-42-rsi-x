#!/bin/sh
# Maintainer only: rebuild KIT_SHA256SUMS.txt after a reviewed change to the kit. Auditors never need this.
set -eu
cd "$(dirname "$0")"
find . -type f -not -path './evidence/*' -not -path './audit_output/*' -not -path '*/__pycache__/*' -not -name KIT_SHA256SUMS.txt |
  sed 's|^\./||' | LC_ALL=C sort | xargs sha256sum > KIT_SHA256SUMS.txt
