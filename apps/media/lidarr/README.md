# Lidarr (music manager)

Part of the music stack, see `docs/music-stack-plan.md`. Lidarr keeps the wanted list, asks Prowlarr's indexers,
sends torrents to qBittorrent (category `music-lidarr`) and imports finished albums into `/media/music`
(hardlink, same NFS filesystem as `/media/downloads`). Navidrome plays that folder. Woodshed also adds music here (`apps/platform/network-policies/navidrome.yaml`).

- Address: **https://lidarr.home.cedricschippers.dev** (home network or Tailscale). Plain manifests in `deployment.yaml`.
- Config: 2 Gi Longhorn volume `lidarr-config` (nightly backup). Runs as UID 1000, mounts the NAS at `/media`.
- First-time setup (in the browser, nothing goes into git): Settings > General > Authentication: Forms + login.
  Root folder `/media/music`. Quality profile FLAC first, MP3 320 fallback, upgrade until FLAC.
  Download client: qBittorrent `qbittorrent.media.svc.cluster.local:8080`, category `music-lidarr`.
  Prowlarr: Settings > Apps > add Lidarr (`http://lidarr.media.svc.cluster.local:8686`).
- API key: `kubectl -n media exec deploy/lidarr -- sh -c "sed -n 's:.*<ApiKey>\(.*\)</ApiKey>.*:\1:p' /config/config.xml"`
- Undo: remove `lidarr/deployment.yaml` from `apps/kustomization.yaml`, the ingress host and Homepage tile;
  `kubectl -n media delete deploy,svc lidarr` (+ `pvc lidarr-config` to drop settings). Prune is off.
