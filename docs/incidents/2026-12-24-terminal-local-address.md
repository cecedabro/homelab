# Homelab terminal: the web app gets its own local address

- **Date noticed:** 2026-12-24
- **Status:** Fixed
- **Affected:** `assistant/terminal`
- **Noticed by:** Claude check from the main homelab chat

## Symptom
The web app of the terminal answered on its own port from another device in the tailnet, not only through `tailscale serve`.

## Impact
None known. One of two locks did not count for devices that are already in the tailnet. The other one, the passkey, was not affected.
Never reachable from the internet or the home network.

## Investigation
- From the Mac: the app's port answered on the terminal's Tailscale address.
- Tailscale 1.106.6 source: without a network card of its own (userspace mode) it passes tailnet connections on to the same port on
  `127.0.0.1` in the pod. "Listens on 127.0.0.1 only" was therefore no protection here.
- Tried in local throwaway containers with the same Tailscale version: an app on `127.0.0.2` is not reachable that way, and is
  through `serve`, which fills in the real name.
- Ruled out: a Unix socket. Without root this version refuses it ("must be root to serve a path or Unix socket").

## Cause
A wrong assumption in the design: that `127.0.0.1` in the pod can only be reached by the containers in it.

## Fix
The app listens on `127.0.0.2`; `serve.json` and the readiness check in `apps/projects/assistant/terminal.yaml` name the same address.
Commit `f0dc544`, one restart of `terminal-0`. Change row 2026-12-24-9.

## Verification
From the Mac: the app's port refuses the connection, the page on 443 gives 200, `/api/ai` without a passkey 401. `ssh pc`, `kubectl` and the
assistant work from the pod. CI fails when the image also answers on `127.0.0.1`.

## Next time (quick check + fix)
From another tailnet device: `curl -m 5 http://<terminal's Tailscale IP>:8080/healthz` must fail. If it answers, look at the address in
`image/entrypoint.sh` (local-ai-agent) and `serve.json`; they must both be `127.0.0.2`.

## Prevention / follow-ups
- CI check on the address: done.
- Second layer in the Tailscale settings: proposed to the owner.

## Recurrences
