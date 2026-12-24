# Navidrome (music player)

Web UI + Subsonic API (phone apps such as Symfonium, Substreamer, Amperfy) for `/media/music`.

- Address: **https://navidrome.home.cedricschippers.dev** (home network or Tailscale). Plain manifests in `deployment.yaml`.
- Mounts only `music/` of the NAS, read-only (Lidarr writes). Database in 2 Gi Longhorn volume `navidrome-data`.
- Woodshed plays music through it (own login, OpenBao `woodshed/music`).
- First start: open the address, the first account you create is the admin (do this right away).
  Rescans hourly (`ND_SCANSCHEDULE`). Transcoding for mobile data is set per player/user in the UI.
- Public access (away from home) is not set up: needs a Cloudflare hostname + Access, see the change log.
- Undo: remove `navidrome/deployment.yaml` from `apps/kustomization.yaml`, the ingress host and Homepage tile;
  `kubectl -n media delete deploy,svc navidrome` (+ `pvc navidrome-data`). Music files stay on the NAS.
