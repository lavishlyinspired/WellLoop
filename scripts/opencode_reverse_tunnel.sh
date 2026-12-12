#!/usr/bin/env bash
# Forward this machine's local OpenCode server to the WellLoop VM so the public
# Ask chat can use the model. The VM's unit points at 127.0.0.1:4096.
#
#   scripts/opencode_reverse_tunnel.sh          # foreground (Ctrl-C to stop)
#   nohup scripts/opencode_reverse_tunnel.sh > /tmp/opencode-tunnel.log 2>&1 &
#
# Requires the OpenCode server on this machine:
#   OPENCODE_BASE_URL=http://127.0.0.1:4096  (opencode serve --port 4096)
#
# The tunnel is a development convenience. If this machine is offline the VM
# falls back to the deterministic answer and says the model is unavailable.
set -euo pipefail
VM="${WELLLOOP_VM:?set WELLLOOP_VM=ubuntu@<host> (no host is committed to this repo)}"
KEY="${WELLLOOP_KEY:-$HOME/.ssh/graphowl_oci}"
PORT="${OPENCODE_PORT:-4096}"

exec ssh -i "$KEY" -o BatchMode=yes -o ExitOnForwardFailure=yes \
  -o ServerAliveInterval=30 -o ServerAliveCountMax=3 \
  -N -R "$PORT:127.0.0.1:$PORT" "$VM"
