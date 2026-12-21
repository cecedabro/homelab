# Homelab repo instructions

**Read [AGENTS.md](AGENTS.md) first**: it is the full guide (layout, nodes, who owns what, how to change and
verify). The hard rules below are copied from it; keep both blocks identical (`scripts/check.sh` checks it).

<!-- hard-rules:start -->
## Hard rules (same block in AGENTS.md and CLAUDE.md; CI fails if they differ)

**Always**
- Every investigated or fixed bug, outage or odd behaviour gets an incident file: follow
  `docs/incidents/README.md` (template `docs/incidents/TEMPLATE.md`). The fix is not finished until the file is
  written, indexed and committed together with any manifest change.
- Before investigating, look in `docs/incidents/` and `git log --grep` for earlier cases; gather evidence
  (logs, counters, status) before restarting anything.
- Every cluster change is logged with undo steps in `docs/changes/changes-YYYY-MM.md` (one row, one category tag,
  see `docs/changes/README.md`). Run `scripts/check.sh` before pushing docs or manifests.
- Restart Flux-managed plain-manifest pods with `kubectl delete pod -l app=<name>`, not `rollout restart`
  (Flux strips the annotation and restarts twice). Never `helm upgrade` an app that Flux manages.
- Secrets created by hand with kubectl or OpenBao are not in git: say so in the change log. Never print or
  commit secret values, unseal keys, tokens, `.env` or key files.
- Shared checkout: other sessions have uncommitted files. Stage only your own files by name, never
  `git add -A`. `git pull --rebase --autostash` before pushing (Flux commits to main as fluxcdbot).

**Needs the owner's yes first (ask in chat, then act)**
- Deleting pods that matter, volumes (PVCs, PVs, Longhorn volumes), backups, namespaces or whole apps.
- Changing special rights: RBAC roles and bindings, ServiceAccount permissions, privileged, hostPath or
  hostNetwork pods, pinned node placement, pinned versions or image policies.
- Anything that touches Ruilingen (deployments, database, secrets, image policy, scaling, network policies);
  other people use it. Read-only checks (logs, status, `/healthz`) are fine.
- Anything that could let torrent traffic leave without the VPN: qBittorrent or any new torrent client, gluetun
  config, `tun0` binding, network policies on the `media` namespace for those pods.
- OpenBao: unseal keys, root token, policies, any new or changed secret path.
- Cloudflare tunnel, Access policies, public hostnames, DNS, the router, Tailscale, anything exposed to the internet.
- Node actions: drain, reboot, remove, replace, control-plane count or the k3s datastore.
- Flux: `prune: true`, suspending Flux beyond a debugging session, changing sources or the bootstrap folder.
- Git: force push, history rewrite, merging someone else's PR, branch protection.
- Backups and restores: schedules or targets, restoring over a live volume, restoring on the live database
  (restore drills on scratch copies need no ask).
- Migrations, bulk imports or renames on the NAS (`/mnt/media-storage`).
- Spending money, creating accounts or tokens, or sending anything to outside services.
- Changing any agent permission or safety setting.

**May do without asking, but log it (change row plus undo steps):** manifest changes in git that Flux applies for
non-protected apps, restarts of non-protected pods with the documented command, scratch-copy rehearsals,
read-only investigation.
<!-- hard-rules:end -->
