#!/bin/sh
# Starts the governor as its own service and user. The experiment cannot read its key, log or memory; they meet only at one socket.
# usage: governor_unit.sh NAME KEYFILE PYTHON governor20.py unit PHASE
# The program finds: key at $CREDENTIALS_DIRECTORY/key, socket folder $RUNTIME_DIRECTORY (create the socket there, mode 0666),
# log folder $STATE_DIRECTORY (survives restarts). The campaign folder appears read-only as /run/campaign.
set -eu
D=$(cd "$(dirname "$0")" && pwd); N=$1; K=$2; shift 2
case "${1##*/}" in python*) P=$1; shift; set -- "$P" -I -B "$@";; esac
exec systemd-run --unit="$N" --quiet -p DynamicUser=yes -p User="${N}" -p LoadCredential=key:"$K" -p RuntimeDirectory="$N" -p RuntimeDirectoryMode=0755 -p StateDirectory="$N" -p StateDirectoryMode=0700 \
  -p ProtectHome=tmpfs -p InaccessiblePaths=-/etc/cain72 -p InaccessiblePaths=-/run/docker.sock -p BindReadOnlyPaths="$D:/run/campaign" -p WorkingDirectory=/run/campaign ${STAGE20_VENV:+-p BindReadOnlyPaths="$STAGE20_VENV:/run/venv"} \
  -p ProtectSystem=strict -p PrivateNetwork=yes -p RestrictAddressFamilies=AF_UNIX -p PrivateTmp=yes -p TemporaryFileSystem=/dev/shm:size=64M,mode=1777 -p PrivateDevices=yes -p ProtectProc=invisible -p NoNewPrivileges=yes -p CapabilityBoundingSet= \
  -p RestrictNamespaces=yes -p SystemCallArchitectures=native -p SystemCallFilter=@system-service -p ProtectKernelTunables=yes -p ProtectControlGroups=yes -p LimitCORE=0 -p MemoryMax=1G -p TasksMax=32 -p UMask=0077 \
  --setenv=PYTHONDONTWRITEBYTECODE=1 "$@"
