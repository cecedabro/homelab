# jellyfin

## Purpose and URL
Media server, https://jellyfin.home.cedricschippers.dev and public jellyfin.cedricschippers.dev via the tunnel.

## Owner area
media. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Helm release via Flux: `HelmRelease` in `apps/platform/flux/helmreleases.yaml`, values in `values.yaml` here. Plus `externalsecret-api.yaml`, `pvc-recover.yaml` (one-off, not applied).

## Namespace and node pinning
`media`; pinned to `k3s-gpu-01` (GPU transcoding, toleration `dedicated=gpu`).

## Storage and backup group
Config and cache Longhorn volumes, `emptyDir` 10 Gi at `/transcode`; NAS `movies` and `tv` only (subPath).

## Secrets (OpenBao paths)
OpenBao `media/jellyfin` -> `jellyfin-api` (Radarr/Sonarr scans).

## Network policy
`apps/platform/network-policies/media.yaml`.

## How to restart
`kubectl -n media rollout restart deploy/jellyfin` (Helm release managed by Flux)

## Dependencies
NAS NFS, GPU node, Radarr/Sonarr.

## Known gotchas and incidents
Runs as UID 1000. See [incident 2026-12-12](../../../docs/incidents/2026-12-12-jellyfin-cache-pvc-full.md). Jellyfin is the one public app: pinned placement needs the owner's yes. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Play a file; `kubectl -n media exec deploy/jellyfin -- du -sh /transcode`.
