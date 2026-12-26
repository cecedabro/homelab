# tls-front

## Purpose and URL
Encrypts traffic between pods, for the path of Dewdrop: the network between the nodes (flannel) is not encrypted, and Dewdrop's chats cross it. No URL.

Two parts: the homelab's own certificate authority (`ca.yaml`) and a small program (`front.py`) that runs next to a service, speaks TLS on 8443
and passes on to `127.0.0.1:8080` in the same pod. The service itself does not change. Used by:

| From | To | Address |
|---|---|---|
| Dewdrop | agent-status (gateway to the PC) | `https://agent-status.ai-agent.svc.cluster.local:8443` |
| Dewdrop | `searxng-home`, `searxng` | `https://<name>.searxng.svc.cluster.local:8443` |
| Dewdrop | `browser-home`, `browser-vpn` | `https://<name>.dewdrop.svc.cluster.local:8443` |
| Cloudflare tunnel | Dewdrop | `https://dewdrop.dewdrop.svc.cluster.local` (ready; the route is still `http`, see [dewdrop](../../projects/dewdrop/README.md)) |

Others (devbox, assistant, Homepage, Traefik) still use the plain 8080. Dewdrop can't: the network rules give it 8443 only.
agent-status to the PC was encrypted already, by the same program on the PC.

## Owner area
main infrastructure (the authority), agents (its users). Must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
`ca.yaml` and three ConfigMaps `tls-front` in `apps/kustomization.yaml`, applied by Flux. `front.py` is a copy of `pc/tls-front/front.py` in
`cecedabro/local-ai-agent`, which has its tests. Change it there first, then copy it.

To add a service: copy the `tls` container, its two volumes, the `https` port and the `Certificate` of `searxng-home.yaml`; open 8443 in its network rules.
The client must trust `ca.crt`, which cert-manager puts in every certificate's Secret.

## Namespace and node pinning
Runs inside the pods it protects. The authority's key: Secret `home-ca` in `cert-manager`.

## Storage and backup group
None. A lost authority is made again by itself; then delete the Secrets `*-tls` and restart the pods in the table.

## Secrets (OpenBao paths)
None in OpenBao: cert-manager makes them in the cluster. Who can read Secrets in `cert-manager` can make certificates that Dewdrop accepts.

## Network policy
In the files of the services.

## How to restart
Restart the pod it is in. Certificates are read at start: they live 5 years and are renewed after 3 years and 4 months, so one restart in the 20 months after
that is enough (every update of an image is one).

## Dependencies
cert-manager.

## Known gotchas and incidents
Dewdrop with `HOME_CA` does not start when an address inside is `http://`. Wrong certificate: Dewdrop says the model is not available and never goes on in plain.
Undo: revert the commit, then `kubectl delete clusterissuer home-ca home-ca-start`, the Certificates and Secrets `*-tls`, and `home-ca` in `cert-manager`.
Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl get certificate -A` is `True` everywhere, and the test in [dewdrop's README](../../projects/dewdrop/README.md#how-to-verify-it-works).
