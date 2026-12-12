#!/usr/bin/env bash
# Keep asking OCI for a free A1.Flex (ARM) instance until capacity appears.
# Stops on success or on the first non-capacity error. Safe to leave running.
#
#   scripts/oci_a1_retry.sh
#   NAME=wellloop OCPUS=2 MEMORY_GB=12 scripts/oci_a1_retry.sh
#
# The tenancy here is Free Tier and ap-hyderabad-1 has a single AD, so the free
# A1 allocation is the only way to add a new instance once the two E2.1.Micro
# slots are used. This loop is that wait.
set -uo pipefail
export PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin

NAME="${NAME:-wellloop}"
OCPUS="${OCPUS:-1}"
MEMORY_GB="${MEMORY_GB:-6}"
SLEEP_SECS="${SLEEP_SECS:-300}"
HERE="$(cd "$(dirname "$0")" && pwd)"

attempt=0
while true; do
  attempt=$((attempt + 1))
  out=$(NAME="$NAME" OCPUS="$OCPUS" MEMORY_GB="$MEMORY_GB" bash "$HERE/oci_launch_wellloop.sh" 2>&1)
  if echo "$out" | grep -q "^LAUNCHED"; then
    echo "$(date -u +%FT%TZ) attempt $attempt: LAUNCHED"
    echo "$out"
    exit 0
  fi
  if echo "$out" | grep -qi "capacity"; then
    echo "$(date -u +%FT%TZ) attempt $attempt: out of capacity, retrying in ${SLEEP_SECS}s"
    sleep "$SLEEP_SECS"
    continue
  fi
  echo "$(date -u +%FT%TZ) attempt $attempt: stopping on a non-capacity error" >&2
  echo "$out" >&2
  exit 1
done
