# Deploying WellLoop on OCI

The judge-facing demo does not need a server: GitHub Pages serves the static 3D
graph and the in-browser Relate WASM demo. This note covers the hosted instance.

## Live instance

WellLoop is deployed on the existing `graphowl-demo` micro:

| Item | Value |
|---|---|
| Public URL | <https://wellloop.graphowl.app/> · <https://wellloop.graphowl.app/#run> |
| Host | `graphowl-demo`, `VM.Standard.E2.1.Micro` (1 GB RAM) |
| Path | `/home/ubuntu/wellloop` |
| Process | `systemd` unit `wellloop.service` |
| Port | `127.0.0.1:8088` (not exposed directly) |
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

`wellloop.graphowl.app` is a hostname on the existing `graphowl-demo` Cloudflare
tunnel (`/home/ubuntu/.cloudflared/config.yml`):

```yaml
ingress:
  - hostname: demo.graphowl.app
    service: http://localhost:8081
  - hostname: wellloop.graphowl.app
    service: http://localhost:8088
  - service: http_status:404
```

The CNAME was created with `cloudflared tunnel route dns graphowl-demo
wellloop.graphowl.app`, which uses the VM's `~/.cloudflared/cert.pem`; no API
token is involved. The unit binds `127.0.0.1:8088` and the host firewall does
not accept 8088, so the HTTPS tunnel is the only public path. `/run` and
`/demo` redirect to their trailing-slash directories.

The model layer runs on the development machine and is forwarded to the VM by
`scripts/opencode_reverse_tunnel.sh` (SSH `-R 4096`), so the public Ask rewrite
uses the free `opencode` model while that tunnel is up. If it drops, the VM
returns the deterministic answer and says the model is unavailable.
