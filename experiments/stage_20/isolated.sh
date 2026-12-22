#!/bin/sh
# Runs one campaign command without network, on a read-only system, without capabilities, keys or logins. Writable: the results folder only.
# usage: isolated.sh UNIT PYTHON run19.py ARGS...     (fetch the beacon first: run19.py train OUT fetch | run19.py final OUT ROUND fetch)
set -eu
D=$(cd "$(dirname "$0")" && pwd); U=$1; shift; mkdir -p "$D/results"
HIDE=""; for p in /root/.config /root/.git-credentials /root/.claude /root/.ssh /root/stage20/key; do [ -e "$p" ] && HIDE="$HIDE -p InaccessiblePaths=$p"; done
exec systemd-run --unit="$U" -p WorkingDirectory="$D" -p PrivateNetwork=yes -p ProtectSystem=strict -p ProtectHome=read-only -p ReadWritePaths="$D/results" -p PrivateTmp=yes -p PrivateDevices=yes -p NoNewPrivileges=yes -p CapabilityBoundingSet= -p RestrictAddressFamilies=AF_UNIX -p ProtectKernelTunables=yes -p ProtectControlGroups=yes $HIDE \
  -p StandardOutput=append:"$D/results/$U.log" -p StandardError=append:"$D/results/$U.log" --setenv=STAGE19_THREADS="${STAGE19_THREADS:-6}" --setenv=PYTHONDONTWRITEBYTECODE=1 "$@"
