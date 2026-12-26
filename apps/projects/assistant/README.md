# Homelab assistant: terminal and local AI

Terminal (phase 1) and the AI that looks (phase 2), live since 2026-12-23; web search, documentation and changes after an approve
button (phase 3) since 2026-12-24; the film helper inside Scopeo since 2026-12-25. Each with the owner's yes. Plan: [docs/assistant-plan.md](../../../docs/assistant-plan.md).

## Purpose and URL
A shell with full rights in a web page, for the owner's phone. `https://homelab-terminal.<tailnet>.ts.net`, over Tailscale only,
then a passkey. The AI is a tab in the same page. Code and security model: `assistant/terminal/README.md` in `cecedabro/local-ai-agent`.

| Part | File | Rights |
|---|---|---|
| `terminal` (shell + Tailscale) | `terminal.yaml`, `rbac.yaml` | cluster-admin |
| `reader` (look tools) | `reader.yaml`, `reader-rbac.yaml` | read status, and logs of chosen namespaces; no Secrets |
| `agent` (the assistant) | `agent.yaml` | none: no keys, no cluster account |
| `web` (web search; the reader's image with `ROLE=web`) | `web.yaml` | SearXNG, and the internet only through the [VPN gateway](../../platform/vpn-gateway/README.md); no keys, no cluster account |
| `hands` (what it may change) | `hands.yaml` | delete pods in 11 namespaces (not Ruilingen); Radarr, Sonarr and qBittorrent logins. Every change needs the owner's button |
| `scopeo-talk` (film helper, the part that talks) | `scopeo-helper.yaml` | the model, `scopeo-copies` to look, Scopeo's inner port (look up films, and add films to the asker's own requests), and `web` to search the web; no app logins |
| `scopeo-copies` (film helper, the part with the downloads) | `scopeo-helper.yaml` | Radarr, Sonarr and qBittorrent logins; can only change to a copy that it offered itself, at most twice a day per title |
| `model` (Qwen3.5 9B, llama.cpp) | `model.yaml` | none |

Why split: the AI reads logs and titles that others can write, so the part that thinks holds nothing worth stealing.
## Owner area
Local AI assistant session. Full rights on the cluster: every change here needs the owner's yes.
## Deployment
Plain manifests in this folder. Images are pinned by digest and changed by hand, never by Flux. The terminal is `OnDelete`: a new
version starts only when the pod is deleted.
## Namespace and node pinning
`assistant`. The terminal is not pinned (prefers not `k3s-gpu-01` and `k3s-cp-01`); the reader runs on the terminal's node, because it
reads the same `repos` volume; the model is pinned to `k3s-gpu-01` and shares the card with Jellyfin.
## Storage and backup group
Longhorn: `hands` 1 Gi (the cards), `home` 10 Gi (settings and keys), `repos` 10 Gi (clones), `ts-state` 1 Gi, `agent` 1 Gi (chats),
`model` 8 Gi (a download). Not backed up on purpose: home holds keys, and work belongs on GitHub.
## Secrets (OpenBao paths)
Reader, hands and `scopeo-copies`: `scopeo/keys` (Radarr, Sonarr) and `assistant/qbittorrent`. Hands and terminal: Secret `hands-approve`, made by hand,
not in git or OpenBao; lost or leaked: `openssl rand -hex 32 | tr -d '\n' | kubectl -n assistant create secret generic hands-approve
--from-file=key=/dev/stdin` after deleting the old one, then restart `hands` and the terminal. Film helper: three keys between it and Scopeo, made by hand, not in git
or OpenBao: `scopeo-talk` (`ASK_KEY`, `SCOPEO_KEY`) and `scopeo-copies` (`SWITCH_KEY`) here, and the same three in Secret `scopeo-helper` in
namespace `scopeo` (`HELPER_ASK_KEY`, `HELPER_LOOKUP_KEY`, `HELPER_SWITCH_KEY`). Lost or leaked: make all three again, at least 32 characters, and
restart both parts and Scopeo. Terminal: none. Made by the owner inside the app: the Tailscale login (link in the `tailscale` container's log), passkeys
(`terminal-passkey add`), the GitHub login (`gh auth login`), and an SSH key whose public half goes on the nodes.
## Network policy
Terminal: nothing in the cluster may connect to it, outgoing is open. Reader, agent and model: `ai-networkpolicy.yaml`, only what each
needs; `apps/platform/network-policies/assistant-reader.yaml` lets the reader into Radarr, Sonarr, qBittorrent and Prometheus,
and `assistant-hands-web.yaml` there lets hands into the first three and web into SearXNG. The agent reaches hands only on 8080 (ask);
approving is on 8081, for the terminal app. Film helper: in `scopeo-helper.yaml`, and `apps/platform/network-policies/assistant-scopeo-copies.yaml` for
the downloads. Only Scopeo and the two parts themselves reach it, and it has no internet. The agent has port 8082, which says only if it is busy.
## How to restart
`kubectl -n assistant delete pod terminal-0`. Ends what is running in the shell; files stay.
The others: `kubectl -n assistant delete pod -l app=reader` (or `agent`, `model`, `web`, `hands`, `scopeo-talk`, `scopeo-copies`). Film helper off: `replicas: 0` for both. Free the GPU quickly: `replicas: 0` in `model.yaml`.
## Dependencies
Terminal: Longhorn, Tailscale, internet; not OpenBao, Traefik, the GPU node or the model, so it still works when those do not.
AI: the GPU node, and the apps it looks at.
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
The clones in `~/repos` (homelab, local-ai-agent) do not update by themselves: `git pull` in the terminal. The AI and the files tab read them.
The model needs about 3 minutes to load after a restart, and its first answer after that takes about a minute.
The app's address `127.0.0.2` is there for a reason: [incident](../../../docs/incidents/2026-12-24-terminal-local-address.md).
Tailscale logged out (key expired): `kubectl -n assistant logs terminal-0 -c tailscale | grep login.tailscale.com | tail -1` gives the link.
Lost every passkey: make a new code from the Mac, see above. Cluster down:
use an SSH app straight to a node.
## How to verify it works
`terminal-0` 2/2 and the other seven 1/1 ready; the page opens with Tailscale on and does not without; `kubectl get nodes` works in it.
