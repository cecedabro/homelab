# traefik

## Purpose and URL
Ingress rules, wildcard certificate and basic-auth secrets for the internal names; Traefik itself is bundled with k3s (not under Flux).

## Owner area
main infrastructure. Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. `ingresses.yaml`, `home-certificate.yaml`, `externalsecret-basic-auth-*.yaml`.

## Namespace and node pinning
Ingresses live in each app namespace; Traefik in `kube-system`.

## Storage and backup group
None.

## Secrets (OpenBao paths)
OpenBao `monitoring/dashboard-login` (ESO builds the bcrypt htpasswd).

## Network policy
Traefik is allowed by every namespace policy.

## How to restart
`kubectl -n kube-system rollout restart deploy/traefik` only with the owner (k3s owns it).

## Dependencies
cert-manager, MetalLB (192.168.50.100).

## Known gotchas and incidents
New name: [runbook](../../../docs/runbooks/add-a-hostname.md). Public hostnames are the owner's. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`curl -I https://<app>.home.cedricschippers.dev`.
