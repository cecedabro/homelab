# Networking

Part of the architecture docs, see [../architecture.md](../architecture.md) for the overview.

## Networking

| Piece | Role |
|---|---|
| **MetalLB** (L2) | gives `LoadBalancer` services an IP from 192.168.50.100–200 |
| **Traefik** (k3s bundled) | single HTTPS entry point at **192.168.50.100**, routes by hostname |
| **cert-manager** | gets a Let's Encrypt wildcard cert `*.home.cedricschippers.dev` via DNS-01 on Cloudflare |
| **Cloudflare DNS** | `*.home.cedricschippers.dev → 192.168.50.100` (DNS-only, private IP: works only at home) |
| **Cloudflare Tunnel** | the only way in from the internet; cloudflared dials out |
| **Tailscale** | personal remote access; also carries Minecraft traffic from the Pi relay |
| **NetworkPolicies** | app namespaces only accept traffic from themselves, Traefik, Homepage, monitoring, LAN/Tailscale and the node addresses (plus the tunnel where public) |

Internal HTTPS names (all `https://<name>.home.cedricschippers.dev`):
`home` (Homepage), `jellyfin`, `sonarr`, `radarr`, `prowlarr`, `readarr`, `qbittorrent`,
`grafana`, `prometheus`*, `alertmanager`*, `longhorn`*, `openbao`, `portainer`, `nextcloud`, `chat` (Open WebUI), `seerr`, `bazarr`, `lidarr`, `navidrome`.
\* behind basic auth (secret `dashboard-login` in `monitoring` / `longhorn-system`).

LoadBalancer IPs still in use (legacy, to be phased out in favour of the names above):

| IP | Service | | IP | Service |
|---|---|---|---|---|
| .100 | Traefik | | .108 | Nextcloud |
| .101 | Homepage | | .109 | FlareSolverr |
| .102 | Jellyfin (TV app) | | .110 | Sonarr |
| .103 | Readarr | | .111 | qBittorrent (arr apps use this) |
| .105 | Prowlarr | | .112 | Grafana |
| .106 | Radarr | | .114 | OpenBao UI |

Freed: .104 (Longhorn) and .113 (Prometheus): only reachable through Traefik + login now.
