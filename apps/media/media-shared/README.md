# media-shared

## Purpose and URL
Shared Longhorn PVC in `media` (100 Gi). **Seems unused** (checked 2026-12-24): no pod mounts it, it is detached and has no backup. The media apps use `nfs-media`.

## Owner area
media. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
`pvc.yaml` is not listed in `apps/kustomization.yaml` (immutable fields); check the file header.

## Namespace and node pinning
`media`.

## Storage and backup group
100 Gi Longhorn.

## Secrets (OpenBao paths)
None.

## Network policy
None.

## How to restart
n/a

## Dependencies
None known.

## Known gotchas and incidents
Deleting a PVC needs the owner's yes. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n media get pvc`.
