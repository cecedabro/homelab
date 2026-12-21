# Homelab

Personal Kubernetes homelab on bare-metal hardware: a k3s cluster that runs a media stack, music, Nextcloud,
monitoring, Minecraft, a portfolio site, Ruilingen (a public shift-swap site) and a local AI agent. Everything is
applied by Flux from this repo; secrets live in OpenBao. Internal HTTPS on `*.home.cedricschippers.dev`.

**Start here:** [AGENTS.md](AGENTS.md) (guide for agents and humans, hard rules) and [docs/README.md](docs/README.md)
(index of all docs). Last checked against `kubectl get nodes`: 2026-12-21.

## Hardware
| Node | IP | Machine | Role |
|---|---|---|---|
| k3s-cp-01 | 192.168.50.10 | Dell Latitude 3420 + USB 4-bay drive caddy | control plane, NFS server (media + backups) |
| k3s-worker-01 | .11 | HP EliteDesk 800 G2 (i7) | workloads, Longhorn storage |
| k3s-worker-02 | .12 | HP EliteDesk 800 G2 (i7) | workloads, Longhorn storage |
| k3s-gpu-01 | .13 | HP Z400 + GTX 1070 | Jellyfin transcoding (taint `dedicated=gpu`), Longhorn storage |
| k3s-worker-03 | .14 | mini PC, 8 CPU / ~8 GiB | workloads (joined 2026-12-20) |
| k3s-worker-04 | .22 | mini PC, 8 CPU / ~8 GiB | workloads (joined 2026-12-20) |

Network: ASUS RT-AX82U + 8-port gigabit switch. Remote access: Tailscale. The old `k3s-uwv-01/02` nodes no longer exist.

## Stack
| Layer | Tools |
|---|---|
| Cluster | k3s v1.35 (SQLite datastore, single control plane), Helm |
| GitOps | Flux v2 (Kustomization `apps` over `./apps`, `prune: false`, Helm releases), Renovate PRs, Flux image automation (Ruilingen) |
| Networking | MetalLB, Traefik, cert-manager (Let's Encrypt DNS-01), Cloudflare Tunnel, Tailscale, NetworkPolicies |
| Storage | Longhorn (3 replicas, nightly backups to the NAS, off-site to Backblaze B2), NFS for media, Postgres StatefulSets per app where needed |
| Secrets | OpenBao + External Secrets Operator |
| Monitoring | Prometheus, Alertmanager (ntfy), Grafana, Homepage |
| Housekeeping | descheduler, system-upgrade-controller, Longhorn trim/backup jobs, encrypted k3s datastore backups |
| Management | Portainer, OpenLens |

## Services
Media (Jellyfin, Sonarr, Radarr, Prowlarr, Readarr, Bazarr, Seerr, qBittorrent behind a Mullvad VPN, FlareSolverr),
music (Lidarr, Navidrome), Nextcloud, Grafana/Prometheus, Homepage, OpenBao, Portainer, Open WebUI, local AI agent,
the portfolio site, two Minecraft Bedrock servers (see `apps/projects/minecraft/minecraft-bedrock-relay.md`), Ruilingen
(`ruilingen`, `ruilingen-test`), weatherstation/dewdrop/woodshed/scrum-agent/searxng.

## Repo layout
| Path | What |
|---|---|
| `apps/<group>/<name>/` | groups `platform`, `media`, `projects` (see `apps/README.md`); manifests and Helm values per app; `apps/kustomization.yaml` lists what Flux applies, `apps/platform/flux/` holds HelmRepositories and HelmReleases |
| `clusters/homelab/` | Flux bootstrap and the Kustomization `apps` |
| `docs/archive/legacy-cluster/` | superseded files of the old `cluster/` and `infrastructure/` folders (not applied) |
| `docs/` | architecture, runbooks, incidents, change log, plans |
| `scripts/` | check and helper scripts (`scripts/check.sh` is the local and CI check) |

Flux applies the repo since 13 October 2026: change a file, push to `main`, and check
`kubectl -n flux-system get kustomization,helmrelease`. No secret values are stored here.
