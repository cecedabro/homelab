# apps/

One folder per app. Apps are grouped by area (Flux still applies `apps/` as one Kustomization via
`apps/kustomization.yaml`; the folders only organise files, objects are identified by kind/name/namespace):

| Group | Contents |
|---|---|
| `platform/` | cluster plumbing: cert-manager, cloudflare, descheduler, external-secrets, flux, homepage, k3s-backup, backup-offsite, longhorn, metallb, network-policies, openbao, portainer, system-upgrade, traefik |
| `media/` | media and music stack: jellyfin, sonarr, radarr, readarr, prowlarr, bazarr, seerr, qbittorrent, flaresolverr, lidarr, navidrome, nfs-media, media-shared |
| `monitoring/` | grafana, prometheus (still at `apps/grafana/` and `apps/prometheus/` until the monitoring session is idle; then they move here) |
| `projects/` | own and peer apps: ai-agent, dewdrop, scrum-agent, searxng, weatherstation, woodshed, open-webui, hva, nextcloud, minecraft |
| `ruilingen/` | `prod/` and `test/`: Ruilingen (protected: changes need the owner's yes; moved 2026-12-21 with the owner's OK, render identical) |

Old paths (before 2026-12-21) map to the new ones in [../docs/path-map.md](../docs/path-map.md).
Every app folder has a `README.md` ([template](README-TEMPLATE.md)). Check: `scripts/check.sh`.
