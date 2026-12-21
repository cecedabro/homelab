# external-secrets

## Purpose and URL
External Secrets Operator and the ClusterSecretStore `openbao` that turns OpenBao values into Kubernetes Secrets.

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Helm release via Flux: `HelmRelease` in `apps/platform/flux/helmreleases.yaml`, values in `values.yaml` here. Plus `clustersecretstore-openbao.yaml`.

## Namespace and node pinning
`external-secrets`.

## Storage and backup group
None.

## Secrets (OpenBao paths)
Authenticates to OpenBao with Kubernetes auth, role `external-secrets` (read-only policy).

## Network policy
None.

## How to restart
`kubectl -n external-secrets rollout restart deploy/external-secrets` (Helm release managed by Flux)

## Dependencies
OpenBao.

## Known gotchas and incidents
OpenBao policies and paths need the owner's yes. Sealed OpenBao means new or changed secrets wait. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl get externalsecret -A` shows `SecretSynced`.
