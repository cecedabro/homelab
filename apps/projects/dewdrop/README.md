# dewdrop

## Purpose and URL
Chat front end for the local AI agent (`chat/` of the local-ai-agent repo). https://dewdrop.cedricschippers.dev, public through the Cloudflare tunnel (route made by hand).

## Owner area
agents (local AI agent peer). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. Kustomization folder: `app.yaml`, `browser.yaml`, `externalsecret.yaml`, `namespace.yaml`, `networkpolicy.yaml`. Images follow Flux image automation (marker comments in `app.yaml` and `browser.yaml`).

`browser.yaml`: two pods with Chromium that Dewdrop's model uses and a person can take over: `browser-home` for General (out from home) and
`browser-vpn` for Uncensored (only through Mullvad). Who has the right: `python -m coder.cli user-rights NAME --add browser` in the pod.

## Namespace and node pinning
`dewdrop` (restricted Pod Security).

## Storage and backup group
`dewdrop-data`: 2 Gi Longhorn volume (default backup group).

`dewdrop-images`: 20 Gi, pictures made in Dewdrop, encrypted by the app. **No backup, on purpose** (Cédric, 2026-12-26). Their keys are in `dewdrop-data`.

## Secrets (OpenBao paths)
`secret/dewdrop/app` (`VAULT_KEY`) through `externalsecret.yaml`: the master key of the encrypted chats. **Lost = every chat lost**;
Cédric has a copy in his password manager. Never change it: with another key Dewdrop refuses to start.
Who switched on the passkey lock needs their passkey or recovery code too: without it nobody can open those chats, also not with this key.
Secret `dewdrop-browser` (`BROWSER_KEY`, between Dewdrop and its browsers) is made by the cluster itself, once; nobody has to keep it.
For a new one: delete the secret, wait until it is back, restart the three pods.
Secret `dewdrop` (`GATEWAY_KEY`, `ADMIN_PASSWORD`) is made by hand, not in git.

## Network policy
`networkpolicy.yaml` in this folder. Uncensored may only use the web through the [VPN gateway](../../platform/vpn-gateway/README.md); Dewdrop's own code keeps the profiles apart.
The browser pods are reached only by Dewdrop. `browser-home` reaches only public websites, `browser-vpn` only the VPN gateway; neither reaches the home network.

## How to restart
`kubectl -n dewdrop delete pod -l app=dewdrop` (browsers: `app=browser-home`, `app=browser-vpn`; open browsers close, logins that were saved stay) (plain manifest managed by Flux; not `rollout restart`)

## Dependencies
agent-status (the only way to the model on the PC), `searxng-home` (web search of General and Clear Source), `searxng` and the VPN gateway (Uncensored). The PC must be on for answers.

## Known gotchas and incidents
Repo `cecedabro/local-ai-agent`. Passkey env `RP_ID`/`ORIGIN`. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n dewdrop get pods`; open the UI.
