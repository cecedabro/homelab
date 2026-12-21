# media-shared

## Purpose and URL
Shared Longhorn PVC in `media` (100 Gi).

## Owner area
media. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. `pvc.yaml` is not listed in `apps/kustomization.yaml` (immutable fields); check the file header.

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
Media apps.

## Known gotchas and incidents
Deleting a PVC needs the owner's yes. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n media get pvc`.
