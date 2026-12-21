# dewdrop

## Purpose and URL
Chat front end for the local AI agent (`chat/` of the local-ai-agent repo). Exposure: see `app.yaml` (no ingress file in this folder).

## Owner area
agents (local AI agent peer). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. Kustomization folder: `app.yaml`, `namespace.yaml`, `networkpolicy.yaml`. Image follows Flux image automation (marker comment in `app.yaml`).

## Namespace and node pinning
`dewdrop` (restricted Pod Security).

## Storage and backup group
2 Gi Longhorn volume (default backup group).

## Secrets (OpenBao paths)
Env from Secrets created by hand (see change log rows tagged dewdrop, not in git).

## Network policy
`networkpolicy.yaml` in this folder.

## How to restart
`kubectl -n dewdrop delete pod -l app=dewdrop` (plain manifest managed by Flux; not `rollout restart`)

## Dependencies
local-ai-agent devbox, searxng, agent-status.

## Known gotchas and incidents
Repo `cecedabro/local-ai-agent`. Passkey env `RP_ID`/`ORIGIN`. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n dewdrop get pods`; open the UI.
