# Open WebUI operations

**When to use:** working on the chat UI.

**Prerequisites:** `kubectl` access; app README in `apps/`.

## Steps

- Chat UI for the Ollama instance on the Windows PC (`http://100.93.62.83:11434` over Tailscale).
  The UI keeps working with the PC off; it just can't answer. Details + first-time steps: `apps/projects/open-webui/README.md`.
- First start takes ~1-2 minutes (downloads a small embedding model); the chart has no readiness
  probe, so Traefik answers 502 until the app listens.
- It is a StatefulSet: restart with `kubectl -n open-webui delete pod open-webui-0`.
- Signup is closed (checked 2026-12-24), although the values file still says `"true"`. To make that explicit, set `ENABLE_SIGNUP` to `"false"` in
  `apps/projects/open-webui/values.yaml`. `WEBUI_SECRET_KEY` lives in the hand-made Secret `open-webui-secret`.

## Verify

App answers on its URL; pods Ready.

## Undo

See the change rows of the app in [../changes/INDEX.md](../changes/INDEX.md).

## Related

[incidents](../incidents/README.md)
