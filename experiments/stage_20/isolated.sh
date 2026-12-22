#!/bin/sh
# Runs one campaign command as a temporary unprivileged user (created by systemd for this unit only).
# usage: isolated.sh UNIT PYTHON run19.py ARGS...     Visible of /root: the campaign folder only (read-only), results/ writable,
# but files there that belong to root or to another user cannot be changed or deleted.
# The folder appears as /run/campaign: use paths relative to it. The rest of /run is empty, so no docker, systemd, dbus or containerd socket exists inside. Limits are enforced by the kernel through systemd.
# GOVERNOR=NAME makes the socket folder of the service started by governor_unit.sh NAME visible as /run/governor: the only socket inside.
set -eu
D=$(cd "$(dirname "$0")" && pwd); U=$1; shift; ID=stage20run; mkdir -p "$D/results"; chmod 1777 "$D/results"
case "${1##*/}" in python*) P=$1; shift; set -- "$P" -I -B "$@";; esac
exec systemd-run --unit="$U" ${ISOLATED_WAIT:+--wait --collect --quiet} -p DynamicUser=yes -p User="$ID" -p WorkingDirectory=/run/campaign \
  -p ProtectHome=tmpfs -p BindReadOnlyPaths="$D:/run/campaign" -p BindPaths="$D/results:/run/campaign/results" ${STAGE20_VENV:+-p BindReadOnlyPaths="$STAGE20_VENV:/run/venv"} -p TemporaryFileSystem=/run -p TemporaryFileSystem=/dev/shm:size=64M,mode=1777 ${GOVERNOR:+-p BindReadOnlyPaths="/run/$GOVERNOR:/run/governor"} ${GOVERNOR:+--setenv=STAGE20_GOVERNOR=/run/governor/governor.sock} -p InaccessiblePaths=-/etc/cain72 \
  -p ProtectSystem=strict -p PrivateNetwork=yes -p RestrictAddressFamilies=AF_UNIX -p PrivateTmp=yes -p PrivateDevices=yes -p PrivateIPC=yes -p ProtectProc=invisible -p ProcSubset=pid \
  -p NoNewPrivileges=yes -p CapabilityBoundingSet= -p RestrictNamespaces=yes -p RestrictSUIDSGID=yes -p LockPersonality=yes -p SystemCallArchitectures=native -p SystemCallFilter=@system-service \
  -p ProtectKernelTunables=yes -p ProtectKernelModules=yes -p ProtectKernelLogs=yes -p ProtectControlGroups=yes -p ProtectClock=yes -p KeyringMode=private -p UMask=0022 \
  -p MemoryMax="${STAGE20_MEMORY:-6G}" -p MemorySwapMax=0 -p TasksMax=64 -p CPUQuota="${STAGE20_CPU:-600%}" -p RuntimeMaxSec="${STAGE20_SECONDS:-172800}" -p LimitCORE=0 \
  -p StandardOutput=append:"$D/results/$U.log" -p StandardError=append:"$D/results/$U.log" --setenv=STAGE19_THREADS="${STAGE19_THREADS:-6}" --setenv=PYTHONDONTWRITEBYTECODE=1 --setenv=HOME=/tmp "$@"
