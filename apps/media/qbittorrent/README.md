# qbittorrent

## Purpose and URL
Torrent client behind a gluetun/Mullvad VPN sidecar (LB 192.168.50.111, https://qbittorrent.home...).

## Owner area
media (protected: owner's yes for any change). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. `deployment.yaml` (qBittorrent + gluetun, images pinned), `externalsecret.yaml`.

## Namespace and node pinning
`media`.

## Storage and backup group
1 Gi config volume `qbittorrent-config`; NAS `/media` for downloads (hardlink imports).

## Secrets (OpenBao paths)
OpenBao `media/gluetun-mullvad` (WireGuard key and address).

## Network policy
`apps/platform/network-policies/media.yaml`: anything that could let torrent traffic bypass the VPN needs the owner's yes.

## How to restart
`kubectl -n media delete pod -l app=qbittorrent` (plain manifest managed by Flux; not `rollout restart`). Gather logs first.

## Dependencies
Mullvad, NAS, Sonarr/Radarr.

## Known gotchas and incidents
[incident 2026-12-09](../../../docs/incidents/2026-12-09-qbittorrent-no-traffic.md), [incident 2026-12-16](../../../docs/incidents/2026-12-16-torrents-stalled-no-seeders.md). `tun0` binding must stay. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n media exec deploy/qbittorrent -c gluetun -- wget -qO- ifconfig.me` shows a Mullvad address; torrents move.
