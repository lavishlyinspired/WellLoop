#!/usr/bin/env bash
# Launch one WellLoop instance. Shape/size are env-overridable; stops on the
# first non-capacity error so a bad request is not retried silently.
set -uo pipefail
export PATH=/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin

NAME="${NAME:-wellloop}"
SHAPE="${SHAPE:-VM.Standard.A1.Flex}"
OCPUS="${OCPUS:-1}"
MEMORY_GB="${MEMORY_GB:-6}"
SUBNET_NAME="${SUBNET_NAME:-subnet-20261012-1626}"
SSH_PUB="${SSH_PUB:-$HOME/.ssh/graphowl_oci.pub}"

oci_q() { oci "$@" 2>&1 | grep -v "SyntaxWarning\|INSTANCE_CONSOLE_CONNECTION"; }

TENANCY=$(grep '^tenancy' ~/.oci/config | cut -d= -f2)
AD=$(oci_q iam availability-domain list -c "$TENANCY" --query 'data[0].name' --raw-output)
SUBNET=$(oci_q network subnet list -c "$TENANCY" --display-name "$SUBNET_NAME" --query 'data[0].id' --raw-output)

IMAGE=$(oci_q compute image list -c "$TENANCY" --operating-system "Canonical Ubuntu" \
  --shape "$SHAPE" --all --output json | python3 -c '
import json, sys
images = [i for i in json.load(sys.stdin)["data"] if i["operating-system-version"] == "24.04"]
images.sort(key=lambda i: i["display-name"])
print(images[-1]["id"] if images else "")')

echo "name=$NAME shape=$SHAPE ocpus=$OCPUS mem=${MEMORY_GB}G ad=$AD"
echo "image=$IMAGE"
echo "subnet=$SUBNET"

ARGS=(compute instance launch
  --availability-domain "$AD" --compartment-id "$TENANCY"
  --shape "$SHAPE"
  --image-id "$IMAGE" --subnet-id "$SUBNET" --assign-public-ip true
  --display-name "$NAME" --ssh-authorized-keys-file "$SSH_PUB")
case "$SHAPE" in
  *Flex) ARGS+=(--shape-config "{\"ocpus\":$OCPUS,\"memoryInGBs\":$MEMORY_GB}") ;;
esac

out=$(oci_q "${ARGS[@]}")

if echo "$out" | grep -q '"lifecycle-state"'; then
  echo "LAUNCHED"
  echo "$out" | python3 -c 'import json,sys; d=json.load(sys.stdin)["data"]; print("id:", d["id"]); print("state:", d["lifecycle-state"])'
else
  echo "FAILED"
  echo "$out" | grep -iE "message|code|capacity|limit|error" | head -10
fi
