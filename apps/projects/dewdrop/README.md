# dewdrop

## Purpose and URL
Chat front end for the local AI agent (`chat/` of the local-ai-agent repo). https://dewdrop.cedricschippers.dev, public through the Cloudflare tunnel (route made by hand).

## Owner area
agents (local AI agent peer). Protected apps and the owner's must-ask list: [AGENTS.md](../../../AGENTS.md).

## Deployment
Plain manifests listed in `apps/kustomization.yaml`, applied by Flux. Kustomization folder: `app.yaml`, `browser.yaml`, `externalsecret.yaml`, `namespace.yaml`, `networkpolicy.yaml`, `pictures.yaml`. Images follow Flux image automation (marker comments in `app.yaml` and `browser.yaml`).

`browser.yaml`: two pods with Chromium that Dewdrop's model uses and a person can take over: `browser-home` for General (out from home) and
`browser-vpn` for Uncensored (only through Mullvad). Who has the right: `python -m coder.cli user-rights NAME --add browser` in the pod.

`pictures.yaml`: https://pictures.home.cedricschippers.dev, a small service that lets Claude sessions make pictures in bulk (`imagegen/API.md` in the repo). Dewdrop's image with
another start command, without its volumes and its vault key: its key gives pictures, never a chat. LAN and Tailscale only; keep it out of the Cloudflare tunnel.

## Namespace and node pinning
`dewdrop` (restricted Pod Security).

## Storage and backup group
`dewdrop-data`: 2 Gi Longhorn volume (default backup group).

`dewdrop-images`: 20 Gi, pictures made in Dewdrop, encrypted by the app. **No backup, on purpose** (Cédric, 2026-12-26). Their texts are there too (`images.db`), from Dewdrop 0.1.56 on; the key to those is in `dewdrop-data`.

## Secrets (OpenBao paths)
`secret/dewdrop/app` (`VAULT_KEY`) through `externalsecret.yaml`: the master key of the encrypted chats. **Lost = every chat lost**;
Cédric has a copy in his password manager. Never change it: with another key Dewdrop refuses to start.
Who switched on the passkey lock needs their passkey or recovery code too: without it nobody can open those chats, also not with this key.
Secret `dewdrop-browser` (`BROWSER_KEY`, between Dewdrop and its browsers) is made by the cluster itself, once; nobody has to keep it.
For a new one: delete the secret, wait until it is back, restart the three pods.
Secret `dewdrop-pictures` (`PICTURES_KEY` for who asks, `GATEWAY_KEY` for the gateway) is made by the cluster too. `PICTURES_KEY` is also in the keychain of Cédric's Mac
(`dewdrop-pictures`), `GATEWAY_KEY` also in `GATEWAY_CLIENTS` of Secret `agent-status` as `pictures:batch:<key>`. For new ones: delete the secret, wait until it is back, put both in
their second place, restart `app=pictures` and `app=agent-status`.
Secret `dewdrop` (`GATEWAY_KEY`, `ADMIN_PASSWORD`) is made by hand, not in git.

## Network policy
`networkpolicy.yaml` in this folder. Uncensored may only use the web through the [VPN gateway](../../platform/vpn-gateway/README.md); Dewdrop's own code keeps the profiles apart.
Dewdrop talks to everything inside the homelab over TLS and accepts only our own certificates ([tls-front](../../platform/tls-front/README.md)). Exception: the VPN gateway,
a proxy that has no TLS; what goes through it is https to the website itself, so inside the homelab only the names of the websites are visible there.
Between the browser and Dewdrop everything under `/api` is sealed once more by Dewdrop itself, so Cloudflare can't read it (`chat/ENCRYPTION.md` in the repo).
The last plain hop is cloudflared to Dewdrop: pages without chats, and the session cookie. To close it, once cloudflared has the certificate authority:
Cloudflare dashboard, the tunnel, public hostname `dewdrop`: type `HTTPS`, URL `dewdrop.dewdrop.svc.cluster.local`, TLS > Certificate Authority Pool `/home-ca/ca.crt`.
The browser pods are reached only by Dewdrop. `browser-home` reaches only public websites, `browser-vpn` only the VPN gateway; neither reaches the home network.

## How to restart
`kubectl -n dewdrop delete pod -l app=dewdrop` (pictures: `app=pictures`; browsers: `app=browser-home`, `app=browser-vpn`; open browsers close, logins that were saved stay) (plain manifest managed by Flux; not `rollout restart`)

## Dependencies
agent-status (the only way to the model on the PC), `searxng-home` (web search of General and Clear Source), `searxng` and the VPN gateway (Uncensored). The PC must be on for answers.

## Known gotchas and incidents
Repo `cecedabro/local-ai-agent`. Passkey env `RP_ID`/`ORIGIN`. Earlier cases: [docs/incidents](../../../docs/incidents/README.md).

## How to verify it works
`kubectl -n dewdrop get pods`; open the UI. The encrypted way inside, without a chat:
`kubectl -n dewdrop exec deploy/dewdrop -c dewdrop -- python -c "import os,ssl,urllib.request as u; c=ssl.create_default_context(cafile=os.environ['HOME_CA']); print(u.urlopen(os.environ['STATUS_URL']+'/healthz',context=c).status)"` prints 200.
