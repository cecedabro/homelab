# Apps and the media stack

Part of the architecture docs, see [../architecture.md](../architecture.md) for the overview. What runs, how it is
deployed, and why it is there. Details, restart commands and gotchas are in each app's README under `apps/`.

"Follows releases" means Flux image automation deploys a new version by itself ([gitops.md](gitops.md)).

## Media and music (namespace `media`, plus `scopeo`)

| App | How it runs | Why / notes |
|---|---|---|
| Jellyfin | Helm, on `k3s-gpu-01` | plays films, series; on the GPU node for transcoding. Public, so it runs as UID 1000 and only mounts `movies` and `tv` |
| Sonarr, Radarr, Prowlarr, Readarr | Helm | wanted lists for series, films, books; Prowlarr manages the indexers for all of them |
| Seerr | Helm | request page: a request goes to Radarr or Sonarr |
| **Scopeo** (own repo, namespace `scopeo`) | manifests + Postgres, version set by hand | invite-only request page for family on top of Seerr, with download progress. Public; without an invited device you only see a "private page" |
| Bazarr | manifests | downloads subtitles: English, plus Dutch for films |
| qBittorrent + gluetun | manifests | torrents, only through the Mullvad VPN: both containers share one network, so there is no other way out |
| FlareSolverr | manifests | gets Prowlarr past Cloudflare checks on some indexers; both go out from the home address, because 1337x refuses the VPN |
| Lidarr, Navidrome | manifests | music manager, and the player that reads `music/` read-only. Woodshed uses both. [Plan](../music-stack-plan.md) |

## Own projects

| Namespace | App | How it runs | Why / notes |
|---|---|---|---|
| `ruilingen` | Ruilingen, https://ruilingen.app | 2 replicas + Postgres, follows releases | shift-swap site that **other people use**: every change needs the owner's yes. Two replicas, so one can restart while the other answers |
| `ruilingen-test` | test copy, https://test.ruilingen.app | 2 replicas + Postgres, follows the `dev` branch | try changes before a release; its data is throwaway |
| `assistant` | homelab terminal, reader, agent, web, hands, model, and the film helper of Scopeo | manifests, images pinned by digest | a shell on the phone, and a local AI that looks by itself and changes something only after a button. See below |
| `ai-agent`, `ai-waker` | devbox, agent-status, waker | manifests; devbox and agent-status follow releases | coding agent. The model runs on the owner's PC; the waker switches the PC on (Wake-on-LAN needs the host network, so it has its own namespace) |
| `dewdrop` | chat page, https://dewdrop.cedricschippers.dev | manifests, follows releases | chat with the model on the PC, through agent-status |
| `browser-home`, `browser-vpn` (in `dewdrop`) | Chromium for Dewdrop | manifests, follow releases | websites for Dewdrop's model, with the person's own logins; one pod out from home, one through the VPN |
| `searxng` | search engine | manifests, version set by hand | web search for Dewdrop and the assistant, not reachable from anywhere else. Two copies: `searxng` goes out through the VPN (Uncensored, the assistant), `searxng-home` from home (Dewdrop's other profiles) |
| `open-webui` | Open WebUI (`chat`) | Helm, on `k3s-worker-01` | chat with Ollama on the PC over Tailscale; answers only while the PC is on |
| `scrum-agent` | Scrum bot: web, worker, tick job | manifests + Postgres, follows releases | for the school team; public at scrum.cedricschippers.dev behind a login |
| `weatherstation` | garden and weather app | manifests + Postgres, follows releases | internal only, no public name yet |
| `woodshed` | guitar practice app (`guitar`) | manifests + Postgres, follows releases | internal only; finds and plays music through Lidarr and Navidrome |
| `sous-chef` | kitchen app: stock, recipes, food encyclopedia | manifests, version set by hand | public at sous-chef.cedricschippers.dev; own login, by invite, guests only read; SQLite on Longhorn; may reach nothing |
| `portfolio`, `hva` | cedricschippers.dev, and the school portfolio with its database | deployed from their own repos, **not by Flux** | here only: the database secret and the network policies |
| `minecraft` | three Bedrock servers: survival (.104), creative (.113), survival 2 (.115) | first two by hand with Helm, third by Flux | the Helm ones have hand-patched probes, so never `helm upgrade` them. From outside: through the relay Pi |

### The homelab assistant (`assistant`)

| Part | May do | Why it is built this way |
|---|---|---|
| `terminal` | everything (cluster-admin, SSH to the nodes and the PC) | full control from the phone. Only over Tailscale and then a passkey; no Service, no Ingress |
| `reader` | read status, logs of chosen namespaces, metrics, repo files, Radarr/Sonarr/qBittorrent | holds the app keys, so the AI never has them. Cannot read Secrets |
| `agent` | call the reader and the model | no keys and no cluster account, so a tricked AI has nothing to misuse |
| `web` | search through SearXNG and read public pages, through the VPN | no keys and no cluster account, so a web page can never get hold of one |
| `hands` | a few fixed changes, only after you press Approve | the agent can only ask; approving goes through a second door with its own key |
| `scopeo-talk` | answer film questions inside Scopeo; can have Scopeo add films to the requests of the person who asks | has no app logins, because Scopeo is on the public internet |
| `scopeo-copies` | prepare a request or another copy | holds the app logins; can only change to a copy it offered itself |
| `model` | answer | Qwen3.5 9B on the GTX 1070; the 9B resisted fake instructions in logs where the 4B did not ([test](../assistant-phase0/README.md)) |

Plan and next phases: [assistant-plan.md](../assistant-plan.md).

## Platform and tools

| Namespace | App | Why |
|---|---|---|
| `flux-system` | Flux | applies this repo ([gitops.md](gitops.md)) |
| `openbao`, `external-secrets` | OpenBao, External Secrets | secret values outside git ([secrets.md](secrets.md)) |
| `cert-manager`, `metallb-system`, `cloudflare` | certificates, LAN addresses, the tunnel | [network.md](network.md) |
| `longhorn-system` | Longhorn | replicated volumes and backups ([storage.md](storage.md)) |
| `monitoring` | Prometheus, Alertmanager, Grafana, Loki, Alloy, exporters | [maintenance-and-monitoring.md](maintenance-and-monitoring.md) |
| `system-upgrade` | system-upgrade-controller | k3s upgrades, only on nodes labelled for it |
| `kube-system` | Traefik, CoreDNS (k3s), descheduler, backup jobs, NVIDIA device plugin | the device plugin was installed by hand, not by Flux |
| `homepage` | Homepage (`home`) | start page with a status dot per app |
| `atlas` | Homelab atlas | map of everything, built by [scripts/atlas](../../scripts/atlas/README.md); the page itself is not in git |
| `portainer` | Portainer | web view of the cluster. Has cluster-admin: guard its password |
| `nextcloud` | Nextcloud | files; SQLite database, admin login from OpenBao |

## How the media stack clicks together

```
 Prowlarr (indexers, FlareSolverr for Cloudflare-protected ones)
     │ syncs indexers to
     ▼
 Scopeo (family) ─► Seerr (requests) ─► Sonarr (TV) / Radarr (films) ──grab──► qBittorrent (gluetun → Mullvad VPN)
                                              │      ▲                              │
                                              │      └── import (hardlink) ◄── /media/downloads
                                              ▼
                              /media/tv or /media/movies, renamed ◄── Bazarr adds subtitles
                                              │
             "Emby/Jellyfin" connection ──► Jellyfin rescans ──► TV app / browser / public URL
```
Music works the same way: Lidarr grabs through Prowlarr and qBittorrent, imports into `/media/music`, Navidrome plays it.

Why hardlinks matter: the torrent keeps seeding from `downloads` while Jellyfin reads the
same bytes from `movies`/`tv`, so nothing is stored twice. It only works because every app
mounts the **same** NFS share at the **same** path and runs as the **same** user (1000).
