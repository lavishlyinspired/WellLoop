# Deploying WellLoop on OCI

The judge-facing demo does not need a server: GitHub Pages serves the static 3D
graph and the in-browser Relate WASM demo. This note is for the optional hosted
instance, and it records exactly where provisioning stands.

## Status (2026-12-12)

Tenancy: **Free Tier**. Region: `ap-hyderabad-1`, one availability domain
(`KcmX:AP-HYDERABAD-1-AD-1`).

| Resource | State |
|---|---|
| `graphowl-demo` | `VM.Standard.E2.1.Micro`, RUNNING |
| `lekha-prod` | `VM.Standard.E2.1.Micro`, RUNNING |
| New `VM.Standard.E2.1.Micro` | rejected: `LimitExceeded` (`standard-e2-micro-core-count`) |
| New `VM.Standard.A1.Flex` (1 OCPU / 6 GB and 2 / 12) | rejected: `InternalError` — "Out of host capacity" |
| OCI Container Registry (OCIR) | `FREE_TIER_NOT_SUPPORTED` |
| OCI DevOps code repositories | none |

So a **new** instance cannot be created right now: the two Always Free micro
slots are occupied, the free A1 allocation has no capacity, and a Free Tier
account cannot launch paid shapes or use OCIR.

## Adding an instance later

The free A1 allocation (up to 4 OCPU / 24 GB) is separate from the micro quota
and is the only path to a new instance. Keep asking for it:

```bash
scripts/oci_a1_retry.sh                 # 1 OCPU / 6 GB, retries every 5 min
NAME=wellloop OCPUS=2 MEMORY_GB=12 scripts/oci_a1_retry.sh
```

The script stops as soon as one launch succeeds, and stops on any error that is
not a capacity error so a bad request is never retried forever. Run it under
`launchd`/`caffeinate` if you want it to survive logout. It uses the existing
`~/.oci/config`, the `subnet-20261012-1626` public subnet, and
`~/.ssh/graphowl_oci.pub`.

## Shipping to an instance over SSH

This follows `charter/deploy/ship.sh`: build nothing on the 1 GB host, copy the
checkout and a virtualenv, and run it under systemd. No Docker or registry is
required.

```bash
VM=ubuntu@<public-ip> KEY=~/.ssh/graphowl_oci DEST=/srv/wellloop
rsync -az --exclude .git --exclude .venv --exclude artifacts -e "ssh -i $KEY" . "$VM:$DEST/"
ssh -i $KEY "$VM" "cd $DEST && python3 -m venv .venv && .venv/bin/pip install -e . && .venv/bin/python -m wellloop.seed --reset"
ssh -i $KEY "$VM" "sudo systemctl enable --now wellloop"
```

Then reverse-proxy port 8000 (Caddy or nginx) and open the firewall rule for
80/443. The app is read-write on its `.rl` store, so run one process per file;
if you want imports to survive, point `WELLLOOP_DB` outside the checkout and do
not run `make sample` on the host.

Alternatively, deploy onto an existing micro (`graphowl-demo` or `lekha-prod`)
instead of waiting for A1 capacity — but both are already serving other apps on
1 GB, so confirm before replacing anything there.
