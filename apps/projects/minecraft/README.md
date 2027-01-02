# minecraft

## Purpose and URL
Three Bedrock servers: survival (192.168.50.104), creative (.113) and survival 2 (.115). Weekly restart, Monday 06:00 UTC. Internet access through a Raspberry Pi relay (`pi-forward.sh`): survival on port 19132, creative on 19133, survival 2 on 19134. `minecraft-bedrock-relay.md` is the old relay, history only.

## Owner area
main infrastructure (hobby app). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Survival and creative: Helm releases installed by hand (`values.yaml`, `values-creative.yaml`), not under Flux. Survival 2 is a plain manifest under Flux, so that its probes can be set in git. Via Flux: `service-nethernet.yaml`, `survival2.yaml`, `cronjob-restart.yaml` via Flux.

## Namespace and node pinning
`minecraft`; pinned to `k3s-worker-01`.

## Storage and backup group
Longhorn volumes per server (default backup group).

## Secrets (OpenBao paths)
None.

## Network policy
None.

## How to restart
`kubectl -n minecraft delete pod -l app=<name>`, with name `minecraft-bedrock-minecraft-bedrock`, `minecraft-creative-minecraft-bedrock` or `minecraft-survival2`.

## Dependencies
Pi relay, port forwards in the Ziggo modem at the relay (no longer a Fritz!Box), Tailscale.

## Known gotchas and incidents
All three servers advertise one public address (`server-public-ip` in `/data/server.properties`, not in git). When it changes, outside play breaks: [incident 2027-01-02](../../../docs/incidents/2027-01-02-minecraft-no-players-from-outside.md).
**Do not `helm upgrade`** without re-applying the probe patch (bottom of `values.yaml`). Probes were hand-patched for NetherNet (see [runbook](../../../docs/runbooks/minecraft.md), [incident 2026-12-12](../../../docs/incidents/2026-12-12-minecraft-udp-ports-crashloop.md)). Images pinned by digest. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Join from a client; `kubectl -n minecraft get pods`.
