# Deploying WellLoop on OCI

The judge-facing demo does not need a server: GitHub Pages serves the static 3D
graph and the in-browser Relate WASM demo. This note covers the hosted instance.

## Live instance

WellLoop is deployed on the existing `graphowl-demo` micro:

| Item | Value |
|---|---|
| Public URL | <http://140.245.247.205:8088/> |
| Host | `graphowl-demo`, `VM.Standard.E2.1.Micro` (1 GB RAM) |
| Path | `/home/ubuntu/wellloop` |
| Process | `systemd` unit `wellloop.service` |
| Port | `8088` (already allowed in the OCI security list) |
| Store | `examples/demo.rl` (embedded Relate, read-write) |

Space check: `/` has **21 GB free** (45 GB total, 55% used). RAM is the tight
resource: about 325 MB free plus 3 GB swap, shared with the existing graphowl
containers. The unit caps the process with `MemoryHigh=350M` / `MemoryMax=600M`
so it cannot starve the host. The app answers health checks in about 2 s.

Re-ship after a change:

```bash
deploy/oci/ship.sh
WELLLOOP_VM=ubuntu@<other-ip> WELLLOOP_KEY=~/.ssh/other deploy/oci/ship.sh
```

The script rsyncs the checkout (no `.git`, `.venv`, `artifacts` or `.env`),
installs `-e .` into `.venv` if needed, installs the unit, restarts it, and
prints the health code. There is no Docker or registry step: `relate-db` ships a
manylinux x86_64 wheel, so a plain venv is enough.

## Why not a new instance

Tenancy: **Free Tier**. Region: `ap-hyderabad-1`, one availability domain
(`KcmX:AP-HYDERABAD-1-AD-1`).

| Resource | State |
|---|---|
| New `VM.Standard.E2.1.Micro` | rejected: `LimitExceeded` (`standard-e2-micro-core-count`) |
| New `VM.Standard.A1.Flex` (1 OCPU / 6 GB) | rejected: `InternalError` — "Out of host capacity" |
| OCI Container Registry (OCIR) | `FREE_TIER_NOT_SUPPORTED` |
| OCI DevOps code repositories | none |

The two Always Free micro slots are already used (`graphowl-demo`,
`lekha-prod`). `scripts/oci_a1_retry.sh` keeps asking for the free A1 allocation
and stops on success or any non-capacity error; run it under `launchd` if you
want it to survive logout.

## Public exposure

The host firewall (`iptables`) accepts only SSH and, now, 8088; the OCI security
list already allowed 8088. Other ports are reachable only through the Cloudflare
tunnel that serves `demo.graphowl.app` (`/home/ubuntu/.cloudflared/config.yml`).
Adding a `wellloop.graphowl.app` route needs a Cloudflare DNS record for the
tunnel, which is not in this repository.
