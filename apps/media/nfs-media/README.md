# nfs-media

## Purpose and URL
PV/PVC `nfs-media` mounting the NAS `192.168.50.10:/mnt/media-storage` into `media`.

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. `pv-pvc.yaml` is applied once by hand (immutable fields).

## Namespace and node pinning
`media`.

## Storage and backup group
NFS, 3600 Gi, no redundancy.

## Secrets (OpenBao paths)
None.

## Network policy
None.

## How to restart
n/a

## Dependencies
cp-01 NFS export.

## Known gotchas and incidents
Deleting this PV/PVC detaches every media app: owner's yes. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n media get pvc nfs-media` is Bound.
