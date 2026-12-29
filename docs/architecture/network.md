# Networking

Part of the architecture docs, see [../architecture.md](../architecture.md) for the overview.

## Networking

| Piece | Role |
|---|---|
| **MetalLB** (L2) | gives `LoadBalancer` services an IP from 192.168.50.100–200 |
| **Traefik** (k3s bundled) | single HTTPS entry point at **192.168.50.100**, routes by hostname |
| **cert-manager** | gets a Let's Encrypt wildcard cert `*.home.cedricschippers.dev` via DNS-01 on Cloudflare. DNS-01, because the names are not reachable from the internet |
| **tls-front** | encrypts Dewdrop's traffic between pods, with the homelab's own certificate authority ([README](../../apps/platform/tls-front/README.md)). The network between nodes itself is not encrypted |
| **Cloudflare DNS** | `*.home.cedricschippers.dev → 192.168.50.100` (DNS-only, private IP: works only at home or over Tailscale) |
| **Cloudflare Tunnel** | the only way in from the internet; cloudflared dials out, so no port is open at home |
| **Tailscale** | personal remote access, the homelab terminal, the PC, and Minecraft traffic from the Pi relay |
| **VPN gateway** | the only way out for Bazarr, one SearXNG, the assistant's web reader and Dewdrop's Uncensored profile: sites see Mullvad, not the home address ([README](../../apps/platform/vpn-gateway/README.md)) |
| **NetworkPolicies** | app namespaces only accept traffic from themselves, Traefik, Homepage, monitoring, LAN/Tailscale and the node addresses (plus the tunnel where public). Most apps are also limited in where they may connect to (`egress-*.yaml`): nothing, only the cluster, or public websites but nothing at home |

## Public names (through the tunnel)

The routes are set by hand in the Cloudflare dashboard, not in git. Changing one needs the owner's yes.

| Name | Goes to |
|---|---|
| `cedricschippers.dev`, `hva-portfolio.cedricschippers.dev` | portfolio sites |
| `jellyfin.cedricschippers.dev` | Jellyfin (its own login) |
| `scopeo.cedricschippers.dev` | Scopeo (invited devices only) |
| `dewdrop.cedricschippers.dev` | Dewdrop (its own login) |
| `sous-chef.cedricschippers.dev` | Sous-chef (its own login, by invite; guests may look around) |
| `scrum.cedricschippers.dev` | scrum-agent (team password) |
| `ruilingen.app`, `test.ruilingen.app` | Ruilingen and its test copy |

## Internal names

All `https://<name>.home.cedricschippers.dev`, except Homepage, which is `home.cedricschippers.dev`:

- Media: `jellyfin`, `seerr`, `sonarr`, `radarr`, `prowlarr`, `readarr`, `bazarr`, `qbittorrent`, `lidarr`, `navidrome`
- Platform: `grafana`, `prometheus`*, `alertmanager`*, `longhorn`*, `atlas`*, `openbao`, `portainer`
- Apps: `nextcloud`, `chat` (Open WebUI), `agent-status`, `weatherstation`, `guitar` (Woodshed), `sous-chef`

\* behind basic auth (Secret `dashboard-login` in `monitoring` / `longhorn-system`; `atlas` checks the same login itself and also accepts Face ID), because these have no login of their own.

The **homelab terminal** has none of these: it is its own device in Tailscale, so it also works when Traefik or the LAN names do not.

## LoadBalancer IPs

| IP | Service | | IP | Service |
|---|---|---|---|---|
| .100 | Traefik | | .108 | Nextcloud |
| .101 | Homepage | | .109 | FlareSolverr |
| .102 | Jellyfin (TV app) | | .110 | Sonarr |
| .103 | Readarr | | .111 | qBittorrent |
| .104 | Minecraft survival | | .112 | Grafana |
| .105 | Prowlarr | | .113 | Minecraft creative |
| .106 | Radarr | | .114 | OpenBao UI |
| .107 | Open WebUI | | .115 | Minecraft survival 2 |

Minecraft, Jellyfin's TV app and Traefik need an address of their own. The others are from before the https names and are to be
phased out. Longhorn and Prometheus lost theirs on purpose: a direct IP goes around the login (.104 and .113 were reused
for Minecraft).

## NetworkPolicies: where they are, and what is missing

- Shared ones in `apps/platform/network-policies/`; `ai-agent`, `assistant`, `dewdrop`, `scopeo`, `scrum-agent`, `searxng`,
  `sous-chef`, `weatherstation`, `woodshed` and `openbao` keep theirs in their own folder.
- No rules for incoming traffic in `minecraft`, `longhorn-system`, `metallb-system`, `cert-manager`, `external-secrets`, `system-upgrade` and `ai-waker`.
- Policies list the node addresses (`10.42.N.0` and `.1`) for health checks and forwarded traffic, for all six nodes
  since 2026-12-25. A new node must be added to each of them.
