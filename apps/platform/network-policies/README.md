# network-policies

## Purpose and URL
NetworkPolicies per namespace (default deny, allow Traefik, Homepage, monitoring, LAN/Tailscale and node pod CIDRs).

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. One file per namespace.

## Namespace and node pinning
Policies live in the namespaces named by each file.

## Storage and backup group
None.

## Secrets (OpenBao paths)
None.

## Network policy
This is it. Broad policy changes need the owner's yes; `media.yaml` guards the VPN path (owner's yes for anything touching qBittorrent), `ruilingen*.yaml` belong to Ruilingen (owner's yes).

## How to restart
n/a

## Dependencies
Every namespace. New node: add its `10.42.N.0/32` and `.1/32` ([runbook](../../../docs/runbooks/add-a-node.md)).

## Known gotchas and incidents
Some apps keep their own policy in their folder (dewdrop, scrum-agent, woodshed, weatherstation, openbao). Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
Apps still reach each other; Homepage dots green.
