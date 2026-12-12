#!/usr/bin/env bash
# Ship WellLoop to an existing OCI VM over SSH. No Docker, no registry.
#
#   deploy/oci/ship.sh
#   WELLLOOP_VM=ubuntu@1.2.3.4 WELLLOOP_KEY=~/.ssh/key deploy/oci/ship.sh
#
# No host is committed: WELLLOOP_VM is required.
#
# The unit hardcodes /home/ubuntu/wellloop, so WELLLOOP_DEST should stay at the
# default unless you also edit deploy/oci/wellloop.service.
set -euo pipefail

HERE="$(cd "$(dirname "$0")/../.." && pwd)"
VM="${WELLLOOP_VM:?set WELLLOOP_VM=ubuntu@<host> (no host is committed to this repo)}"
KEY="${WELLLOOP_KEY:-$HOME/.ssh/graphowl_oci}"
DEST="${WELLLOOP_DEST:-/home/ubuntu/wellloop}"
SSH="ssh -i $KEY -o BatchMode=yes -o StrictHostKeyChecking=accept-new"
SCP="scp -i $KEY -o BatchMode=yes -o StrictHostKeyChecking=accept-new"

echo "== syncing $HERE -> $VM:$DEST"
rsync -az \
  --exclude .git --exclude .venv --exclude artifacts --exclude node_modules \
  --exclude __pycache__ --exclude .env \
  --exclude '*.rl.v1-backup' \
  --exclude 'WellLoop_2.0_*.md' --exclude 'WellLoop_Neo4j_*.md' \
  --exclude 'HACKATHON_PLAN.md' \
  --exclude 'WellLoop_Redesign*' --exclude 'wellloop-run-refined.html' \
  --exclude 'notes.md' --exclude 'llmnotes.md' \
  --exclude 'lekhaai.png' --exclude 'mobile app.png' \
  -e "ssh -i $KEY -o BatchMode=yes -o StrictHostKeyChecking=accept-new" \
  "$HERE/" "$VM:$DEST/"

echo "== dependencies"
$SSH "$VM" "cd $DEST && test -d .venv || python3 -m venv .venv; .venv/bin/pip install -q -e '.[agent]'"

echo "== service"
$SCP "$HERE/deploy/oci/wellloop.service" "$VM:/tmp/wellloop.service" >/dev/null
$SSH "$VM" "sudo install -m 644 /tmp/wellloop.service /etc/systemd/system/wellloop.service && sudo systemctl daemon-reload && sudo systemctl restart wellloop"

echo "== health"
$SSH "$VM" "sleep 4; curl -s -o /dev/null -w 'local health %{http_code}\n' http://127.0.0.1:8088/api/health"
