# nextcloud

## Purpose and URL
Files, https://nextcloud.home.cedricschippers.dev (LB 192.168.50.108).

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Helm release via Flux: `HelmRelease` in `apps/platform/flux/helmreleases.yaml`, values in `values.yaml` here. Plus `externalsecret.yaml`, `nfs-pvc.yaml`.

## Namespace and node pinning
`nextcloud`.

## Storage and backup group
Longhorn config plus the NAS (`nfs-pvc.yaml`, 3600 Gi, no backup).

## Secrets (OpenBao paths)
OpenBao `nextcloud/nextcloud-admin`.

## Network policy
`apps/platform/network-policies/nextcloud.yaml`.

## How to restart
`kubectl -n nextcloud rollout restart deploy/nextcloud` (Helm release managed by Flux)

## Dependencies
NAS. The database is SQLite, on the config volume.

## Known gotchas and incidents
Admin password changes also need a reset inside the app (commands in `externalsecret.yaml`). Trusts the pod network as proxy. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Login page loads over https.
