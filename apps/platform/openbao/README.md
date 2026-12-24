# openbao

## Purpose and URL
Secret store, https://openbao.home.cedricschippers.dev (manual Shamir unseal).

## Owner area
main infrastructure (owner approval for everything). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Helm release via Flux: `HelmRelease` in `apps/platform/flux/helmreleases.yaml`, values in `values.yaml` here. Plus `networkpolicy.yaml`, `bootstrap.sh`.

## Namespace and node pinning
`openbao`; node IPs listed in `networkpolicy.yaml`.

## Storage and backup group
Longhorn volume (default backup group).

## Secrets (OpenBao paths)
Unseal keys and root token only in the password manager. Never print values.

## Network policy
`networkpolicy.yaml` (add new nodes' pod CIDR).

## How to restart
Pod restart means unseal again: [runbook](../../../docs/runbooks/after-power-cut.md).

## Dependencies
Longhorn.

## Known gotchas and incidents
Excluded from the descheduler, because a restart means unsealing by hand. Alert `OpenBaoSealed`. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Homepage dot green; `bao status` shows Sealed false.
