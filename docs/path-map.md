# Path map: where apps moved (folder consolidation, phase 5)

Flux identifies objects by kind, name and namespace, not by file path, so these moves changed nothing in the
cluster (`kubectl kustomize apps/` output was byte-identical before and after each move). Older docs, change rows,
incident files and some comments inside manifests and values files still say the old path: look it up here.
(Manifests and values were deliberately not edited: their content feeds ConfigMaps, which would trigger Helm upgrades.)

| Old path | New path | Moved |
|---|---|---|
| `apps/cert-manager/` | `apps/platform/cert-manager/` | 2026-12-21 |
| `apps/cloudflare/` | `apps/platform/cloudflare/` | 2026-12-21 |
| `apps/descheduler/` | `apps/platform/descheduler/` | 2026-12-21 |
| `apps/external-secrets/` | `apps/platform/external-secrets/` | 2026-12-21 |
| `apps/flux/` | `apps/platform/flux/` | 2026-12-21 |
| `apps/homepage/` | `apps/platform/homepage/` | 2026-12-21 |
| `apps/k3s-backup/` | `apps/platform/k3s-backup/` | 2026-12-21 |
| `apps/backup-offsite/` | `apps/platform/backup-offsite/` | 2026-12-21 |
| `apps/longhorn/` | `apps/platform/longhorn/` | 2026-12-21 |
| `apps/metallb/` | `apps/platform/metallb/` | 2026-12-21 |
| `apps/network-policies/` | `apps/platform/network-policies/` | 2026-12-21 |
| `apps/openbao/` | `apps/platform/openbao/` | 2026-12-21 |
| `apps/portainer/` | `apps/platform/portainer/` | 2026-12-21 |
| `apps/system-upgrade/` | `apps/platform/system-upgrade/` | 2026-12-21 |
| `apps/traefik/` | `apps/platform/traefik/` | 2026-12-21 |
| `apps/bazarr/` | `apps/media/bazarr/` | 2026-12-21 |
| `apps/flaresolverr/` | `apps/media/flaresolverr/` | 2026-12-21 |
| `apps/jellyfin/` | `apps/media/jellyfin/` | 2026-12-21 |
| `apps/lidarr/` | `apps/media/lidarr/` | 2026-12-21 |
| `apps/navidrome/` | `apps/media/navidrome/` | 2026-12-21 |
| `apps/prowlarr/` | `apps/media/prowlarr/` | 2026-12-21 |
| `apps/qbittorrent/` | `apps/media/qbittorrent/` | 2026-12-21 |
| `apps/radarr/` | `apps/media/radarr/` | 2026-12-21 |
| `apps/readarr/` | `apps/media/readarr/` | 2026-12-21 |
| `apps/seerr/` | `apps/media/seerr/` | 2026-12-21 |
| `apps/sonarr/` | `apps/media/sonarr/` | 2026-12-21 |
| `apps/nfs-media/` | `apps/media/nfs-media/` | 2026-12-21 |
| `apps/media-shared/` | removed 2026-12-24 (was `apps/media/media-shared/`) | 2026-12-21 |
| `apps/ai-agent/` | `apps/projects/ai-agent/` | 2026-12-21 |
| `apps/dewdrop/` | `apps/projects/dewdrop/` | 2026-12-21 |
| `apps/scrum-agent/` | `apps/projects/scrum-agent/` | 2026-12-21 |
| `apps/searxng/` | `apps/projects/searxng/` | 2026-12-21 |
| `apps/weatherstation/` | `apps/projects/weatherstation/` | 2026-12-21 |
| `apps/woodshed/` | `apps/projects/woodshed/` | 2026-12-21 |
| `apps/open-webui/` | `apps/projects/open-webui/` | 2026-12-21 |
| `apps/hva/` | `apps/projects/hva/` | 2026-12-21 |
| `apps/nextcloud/` | `apps/projects/nextcloud/` | 2026-12-21 |
| `apps/minecraft/` | `apps/projects/minecraft/` | 2026-12-21 |
| `cluster/metallb-config.yaml` | `docs/archive/legacy-cluster/metallb-config.yaml` (superseded, not applied) | 2026-12-21 |
| `infrastructure/longhorn/values.yaml` (empty) | `docs/archive/legacy-cluster/longhorn-values-empty.yaml` | 2026-12-21 |
| `apps/ruilingen/` | `apps/ruilingen/prod/` | 2026-12-21 |
| `apps/ruilingen-test/` | `apps/ruilingen/test/` | 2026-12-21 |
| `apps/grafana/` | `apps/monitoring/grafana/` | 2026-12-22 |
| `apps/prometheus/` | `apps/monitoring/prometheus/` | 2026-12-22 |
