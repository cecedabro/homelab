# minecraft

## Purpose and URL
Two Bedrock servers (survival .104, creative .113) plus a second survival world, weekly restart. Internet access through a Raspberry Pi relay, see `minecraft-bedrock-relay.md`.

## Owner area
main infrastructure (hobby app). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Two Helm releases installed by hand (`values.yaml`, `values-creative.yaml`), not under Flux; plain manifests `service-nethernet.yaml`, `survival2.yaml`, `cronjob-restart.yaml` via Flux.

## Namespace and node pinning
`minecraft`; pinned to `k3s-worker-01`.

## Storage and backup group
Longhorn volumes per server (default backup group).

## Secrets (OpenBao paths)
None.

## Network policy
None.

## How to restart
`kubectl -n minecraft delete pod -l app=<release>`.

## Dependencies
Pi relay, Fritz!Box port forwards, Tailscale.

## Known gotchas and incidents
**Do not `helm upgrade`** without re-applying the probe patch (bottom of `values.yaml`). Probes were hand-patched for NetherNet (see [runbook](../../../docs/runbooks/minecraft.md), [incident 2026-12-12](../../../docs/incidents/2026-12-12-minecraft-udp-ports-crashloop.md)). Images pinned by digest. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Join from a client; `kubectl -n minecraft get pods`.
