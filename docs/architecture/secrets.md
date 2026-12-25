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
**Why this way:** the repo is public, so values cannot be in git. OpenBao holds them, and because the apps read normal Kubernetes
Secrets, they keep running while OpenBao is sealed ([decision](../decisions/0005-one-openbao.md)).

| OpenBao path | Kubernetes Secret | Used by |
|---|---|---|
| `cloudflare/cloudflared-token` | `cloudflare/cloudflared-token` | tunnel connectors |
| `cert-manager/cloudflare` | `cert-manager/cloudflare-api-token` | DNS-01 challenges (Zone DNS:Edit only) |
| `dewdrop/app` | `dewdrop/dewdrop-vault` | master key of the encrypted chats in Dewdrop (property `VAULT_KEY`) |
| `backup/b2` | `kube-system/offsite-backup-b2` | Backblaze B2 key + rclone crypt password |
| `kube-system/k3s-backup` | `kube-system/k3s-backup-passphrase` | k3s datastore backup encryption |
| `monitoring/ntfy` | `monitoring/alertmanager-ntfy`, `kube-system/offsite-backup-ntfy` | alerts and the backup message |
| `monitoring/dashboard-login` | `dashboard-login` + `dashboard-basic-auth` (monitoring, longhorn-system; atlas only the second) | basic auth, and the password login of the atlas; ESO generates the bcrypt htpasswd |
| `monitoring/grafana` | `monitoring/grafana-admin` | Grafana admin |
| `monitoring/exportarr` | `monitoring/exportarr-keys` | API keys for the arr exporters |
| `media/gluetun-mullvad` | `media/gluetun-mullvad` | VPN sidecar of qBittorrent |
| `vpn-gateway/mullvad` | `vpn-gateway/vpn-gateway-mullvad` | [vpn-gateway](../../apps/platform/vpn-gateway/README.md), its own Mullvad device |
| `media/jellyfin` | `media/jellyfin-api` | Radarr/Sonarr → Jellyfin library scans |
| `scopeo/app` | `scopeo/scopeo-app`, `scopeo/scopeo-db` | Scopeo session key and database |
| `scopeo/keys` | `scopeo/scopeo-keys`, `assistant/reader-arr` (reader, hands, `scopeo-copies`) | Radarr, Sonarr and Seerr keys |
| `assistant/qbittorrent` | `assistant/reader-qbittorrent` | the assistant's reader, hands and `scopeo-copies` |
| `woodshed/music` | `woodshed/woodshed-music` | Navidrome login and Lidarr key |
| `nextcloud/nextcloud-admin` | `nextcloud/nextcloud-admin` | Nextcloud admin |
| `hva/portfolio-db-secret` | `hva/portfolio-db-secret` | portfolio Postgres |
| `ruilingen/app`, `ruilingen/db` | `ruilingen/ruilingen-app`, `ruilingen/ruilingen-db` | Ruilingen and its database |
| `ruilingen/test`, `ruilingen/test-db` | `ruilingen-test/ruilingen-test-app`, `ruilingen-test-db` | the test copy |
| `ai-agent/devbox`, `ai-agent/waker` | `ai-agent/devbox`, `ai-waker/waker` | coding agent, Wake-on-LAN token |
| `scrum-agent/app`, `scrum-agent/db` | `scrum-agent/scrum-agent-app`, `-db` | Scrum bot (also reads the two `ai-agent` paths) |

## Made by hand, not in OpenBao or git

A rebuild does not bring these back: make them again, or restore them from the k3s datastore backup.

| Secret | Used by |
|---|---|
| `flux-system/homelab-git-write` | Flux's write deploy key. On purpose: Flux needs it before anything else can sync |
| `ai-agent/agent-status` | gateway tokens |
| `dewdrop/dewdrop` | gateway key, admin password |
| `open-webui/open-webui-secret` | session key |
| `searxng/searxng` | instance key |
| `weatherstation/weatherstation-app`, `weatherstation-db` | app and database logins |
| `woodshed/woodshed-app`, `woodshed-db` | app and database logins |
| `assistant/hands-approve` | the owner's approve button; only the terminal app and `hands` have it |
| `assistant/scopeo-talk`, `assistant/scopeo-copies`, `scopeo/scopeo-helper` | three keys between Scopeo and its film helper; the same values on both sides |

Also by hand: ConfigMap `homepage/homepage-links` (the terminal's address contains the Tailscale name), the login keys and
passkeys inside the homelab terminal's volume, and the settings made in each app's own web page.

Rule of thumb: **values live in OpenBao, the repo only says where they go.** Moving the hand-made app secrets there is an open cleanup.
