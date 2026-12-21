# Secrets

Part of the architecture docs, see [../architecture.md](../architecture.md) for the overview.

## Secrets

```
 OpenBao (namespace openbao, manual Shamir unseal, KV v2 at secret/)
     │  Kubernetes auth, role "external-secrets" (read-only policy)
     ▼
 External Secrets Operator ── ClusterSecretStore "openbao"
     │  ExternalSecret per secret, refresh every hour
     ▼
 normal Kubernetes Secrets ──► apps (env vars / mounted)
```
| OpenBao path | Kubernetes Secret | Used by |
|---|---|---|
| `monitoring/grafana` | `monitoring/grafana-admin` | Grafana admin |
| `media/gluetun-mullvad` | `media/gluetun-mullvad` | VPN sidecar of qBittorrent |
| `media/jellyfin` | `media/jellyfin-api` | Radarr/Sonarr → Jellyfin library scans |
| `hva/portfolio-db-secret` | `hva/portfolio-db-secret` | portfolio Postgres |
| `cloudflare/cloudflared-token` | `cloudflare/cloudflared-token` | tunnel connectors |
| `nextcloud/nextcloud-admin` | `nextcloud/nextcloud-admin` | Nextcloud admin |
| `cert-manager/cloudflare` | `cert-manager/cloudflare-api-token` | DNS-01 challenges (Zone DNS:Edit only) |
| `ruilingen/app` | `ruilingen/ruilingen-app` | Ruilingen session secret + planning address |
| `backup/b2` | `kube-system/offsite-backup-b2` | Backblaze B2 key + rclone crypt password (off-site backups) |
| `monitoring/ntfy` | `monitoring/alertmanager-ntfy` | Alertmanager → ntfy URLs |
| `monitoring/dashboard-login` | `dashboard-login` + `dashboard-basic-auth` (monitoring, longhorn-system) | basic auth; ESO generates the bcrypt htpasswd |
| `kube-system/k3s-backup` | `kube-system/k3s-backup-passphrase` | k3s datastore backup encryption |

Not in OpenBao: Flux's write deploy key (`flux-system/homelab-git-write`), which Flux needs before
anything else can sync.
Rule of thumb: **values live in OpenBao, the repo only says where they go.**
