# Homelab terminal (assistant phase 1)

Deployed 2026-12-23 with the owner's yes to full cluster rights. Plan: [docs/assistant-plan.md](../../../docs/assistant-plan.md).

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
## The nodes
`ssh k3s-cp-01` and so on (user `cedric`; names in `~/.ssh/config` on the `home` volume). Not yet on `k3s-worker-04`: it refuses the
Mac's key too, so its key has to be added with the password (`ssh-copy-id k3s-worker-04`).
## The PC
`ssh pc` and `ai status` work in the terminal as on the Mac (admin on the PC), when the PC is awake. The pod has no tailnet network
card, so `~/.ssh/config` has `ProxyCommand tailnet-nc %h %p`, which goes through the Tailscale container. That file, `known_hosts`
and `~/.local/bin/{ai,tailnet-nc}` are on the `home` volume, made by hand. The terminal's public key is in
`C:\ProgramData\ssh\administrators_authorized_keys` on the PC; take the line `homelab-terminal` out to close it.
## Add a phone or other device
1. Make a setup code (works once, for 10 minutes). On the Mac:
   `kubectl --context homelab -n assistant exec terminal-0 -c shell -- terminal-passkey add`.
   In the terminal itself, when another device is already signed in: `terminal-passkey add`.
2. On the new device, with Tailscale on: open the page, tap "Set up this device", enter the code, tap "Add passkey".
3. Safari: Share, Add to Home Screen.

See or remove devices: `terminal-passkey list`, `terminal-passkey remove <number>`. Lost phone: remove it there and in Tailscale.
## Known gotchas and incidents
Tailscale logged out (key expired): `kubectl -n assistant logs terminal-0 -c tailscale | grep login.tailscale.com | tail -1` gives the link.
Lost every passkey: make a new code from the Mac, see above. Cluster down:
use an SSH app straight to a node.
## How to verify it works
Pod 2/2 ready; the page opens with Tailscale on and does not without; `kubectl get nodes` works in it.
