# Homelab terminal (assistant phase 1)

**Not deployed yet.** Waits for the owner's yes to the rights below. Plan: [docs/assistant-plan.md](../../../docs/assistant-plan.md).

## Purpose and URL
A shell with full rights in a web page, for the owner's phone. `https://homelab-terminal.<tailnet>.ts.net`, over Tailscale only,
then a passkey. Code and security model: `assistant/terminal/README.md` in `cecedabro/local-ai-agent`.
## Owner area
Local AI assistant session. Full rights on the cluster: every change here needs the owner's yes.
## Deployment
Plain manifests in this folder. The image is pinned by digest and changed by hand. `OnDelete`: a new version starts only when
the pod is deleted.
## Namespace and node pinning
`assistant`. Not pinned; prefers not to run on `k3s-gpu-01` and `k3s-cp-01`.
## Storage and backup group
Longhorn: `home` 10 Gi (settings and keys), `repos` 10 Gi (clones), `ts-state` 1 Gi. Not backed up on purpose: home holds
keys, and work belongs on GitHub.
## Secrets (OpenBao paths)
None. Made by the owner inside the app: the Tailscale login (link in the `tailscale` container's log), passkeys
(`terminal-passkey add`), the GitHub login (`gh auth login`), and an SSH key whose public half goes on the nodes.
## Network policy
Nothing may connect to the pod. Outgoing is open.
## How to restart
`kubectl -n assistant delete pod terminal-0`. Ends what is running in the shell; files stay.
## Dependencies
Longhorn, Tailscale, internet. Not OpenBao, Traefik, the GPU node or any AI model.
## Known gotchas and incidents
Lost every passkey: `kubectl -n assistant exec -it terminal-0 -c shell -- terminal-passkey add` from the Mac. Cluster down:
use an SSH app straight to a node.
## How to verify it works
Pod 2/2 ready; the page opens with Tailscale on and does not without; `kubectl get nodes` works in it.
