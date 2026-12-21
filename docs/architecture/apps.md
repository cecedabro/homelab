# Apps and the media stack

Part of the architecture docs, see [../architecture.md](../architecture.md) for the overview.

## Apps

| Namespace | Apps | Notes |
|---|---|---|
| `media` | Jellyfin, Sonarr, Radarr, Prowlarr, Readarr, qBittorrent (+gluetun VPN), FlareSolverr, **Seerr** (request UI: users ask for a movie/series, it goes to Radarr/Sonarr), **Bazarr** (downloads English subtitles for Radarr/Sonarr items) | arr apps + qBittorrent mount the whole NAS at `/media` and run as UID 1000 so imports hardlink. **Jellyfin** (public) runs as UID 1000 (not root) and only mounts `movies` and `tv` (subPath, read-write), nothing else of the NAS |
| `monitoring` | Prometheus, Alertmanager, Grafana, node-exporter, kube-state-metrics | 10 alert rules → ntfy |
| `nextcloud` | Nextcloud | admin from OpenBao |
| `homepage` | Homepage dashboard | status dot per app |
| `openbao`, `external-secrets` | secrets | see above |
| `cert-manager` | certificates | |
| `cloudflare` | cloudflared | plain Deployment, pinned version |
| `hva`, `portfolio` | portfolio site, web app + Postgres | deployed from the portfolio repo |
| `minecraft` | 2× Bedrock server (survival .104, creative .113) | NetherNet (TCP 19132 + UDP 32000-32019 per server, `apps/projects/minecraft/service-nethernet.yaml`, externalTrafficPolicy Cluster); internet via the relay Pi at mom's (Fritz!Box forwards, `apps/projects/minecraft/pi-forward.sh`) |
| `portainer` | Portainer | cluster-admin: guard its password |
| `open-webui` | Open WebUI (chat UI for Ollama on the Windows PC over Tailscale) | StatefulSet pinned to k3s-worker-01 (only node with Tailscale), 5 Gi Longhorn; works only while the PC is on; https://chat.home.cedricschippers.dev |
| `ai-agent`, `ai-waker` | Local AI coding agent: devbox pod (tmux, OpenCode, loop harness) and a Wake-on-LAN relay for the PC | Model runs on the PC (llama-server, alias `coder`); devbox is restricted PSA, no inbound, egress only internet/Tailscale/waker/PC; waker is hostNetwork on k3s-worker-01 (192.168.50.11:9009, token). Repo github.com/cecedabro/local-ai-agent; setup in `apps/projects/ai-agent/README.md` |
| `media` (music) | **Lidarr** (music manager), **Navidrome** (music server, reads `/media/music` read-only) | plan and status: `docs/music-stack-plan.md`, app READMEs |
| `ruilingen` | Ruilingen (shift-swap site, own repo `cecedabro/ruilingen-portaal`) | 1 replica (SQLite on RWO); public at ruilingen.app via the tunnel; image bumped by Flux image automation |

## How the media stack clicks together

```
 Prowlarr (indexers, FlareSolverr for Cloudflare-protected ones)
     │ syncs indexers to
     ▼
 Seerr (requests) ──► Sonarr (TV) / Radarr (movies) ──grab──► qBittorrent (through gluetun → Mullvad VPN)
     ▲                                        │ downloads to /media/downloads
     │ import (hardlink, same filesystem)     │
     └────────────────────────────────────────┘
     │ files land in /media/tv or /media/movies, renamed
     ▼
 "Emby/Jellyfin" connection ──► Jellyfin rescans ──► TV app / browser / public URL
```
Why hardlinks matter: the torrent keeps seeding from `downloads` while Jellyfin reads the
same bytes from `movies`/`tv`, so nothing is stored twice. It only works because every app
mounts the **same** NFS share at the **same** path and runs as the **same** user (1000).
