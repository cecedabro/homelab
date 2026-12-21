# readarr

## Purpose and URL
Book manager, https://readarr.home.cedricschippers.dev.

## Owner area
media. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Helm release via Flux: `HelmRelease` in `apps/platform/flux/helmreleases.yaml`, values in `values.yaml` here.

## Namespace and node pinning
`media`.

## Storage and backup group
Config Longhorn volume; whole NAS via `existingClaim: nfs-media`.

## Secrets (OpenBao paths)
None in git.

## Network policy
`apps/platform/network-policies/media.yaml`.

## How to restart
`kubectl -n media rollout restart deploy/readarr` (Helm release managed by Flux)

## Dependencies
Prowlarr, qBittorrent (LB .111).

## Known gotchas and incidents
Runs as UID 1000 so imports hardlink. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
UI loads; queue imports.
