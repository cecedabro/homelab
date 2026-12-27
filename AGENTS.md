# AGENTS.md: guide for agents (and humans) working in this repo

Kubernetes homelab (k3s, Flux GitOps). Keep this file short: it is loaded every session. Detail lives in the
docs linked below; load only the one you need.

## What this is
- 6 nodes, k3s v1.35, Flux v2 applies this repo (`main`) to the cluster. `prune: false`: deleting a file from git
  does **not** delete the object. Secrets live in OpenBao, git only says where they go.
- Internal HTTPS names: `https://<app>.home.cedricschippers.dev` (Traefik 192.168.50.100). Public: Cloudflare Tunnel.

| Node | IP | Role |
|---|---|---|
| k3s-cp-01 | .10 | control plane (SQLite datastore), NFS server `/mnt/media-storage`, Longhorn, control-plane taint |
| k3s-worker-01 / 02 | .11 / .12 | workloads, Longhorn (HP EliteDesk 800 G2) |
| k3s-gpu-01 | .13 | Jellyfin, the assistant's model, taint `dedicated=gpu`, Longhorn |
| k3s-worker-03 / 04 | .14 / .22 | workloads, Longhorn (HP EliteDesk 800 G2, joined 2026-12-20) |

## Where things are
| Need | File |
|---|---|
| Overview and node/stack tables | [README.md](README.md) |
| Index of all docs | [docs/README.md](docs/README.md) |
| How it fits together | [docs/architecture.md](docs/architecture.md) |
| Task runbooks (unseal, restart, add app/node, restore) | [docs/operations.md](docs/operations.md) |
| Past bugs and fixes | [docs/incidents/README.md](docs/incidents/README.md) |
| History of cluster changes with undo steps | `docs/changes/` (index: `docs/changes/INDEX.md`, by date: `docs/TIMELINE.md`) |
| One app | `apps/<group>/<name>/README.md` (groups: platform, media, monitoring, projects, ruilingen; map of old paths: `docs/path-map.md`) (template `apps/README-TEMPLATE.md`) |
| Runbooks, decisions, open follow-ups | `docs/runbooks/`, `docs/decisions/`, `docs/open-followups.md` |
| Monthly docs check | `docs/runbooks/docs-health.md` |

## Areas and owners
Sessions share one checkout. Stay in your area; ask the main infrastructure chat for anything shared.
Main infrastructure chat (cluster, Flux, storage, network, secrets, docs structure); media-stack (`apps/media/` Jellyfin,
Sonarr, Radarr, Prowlarr, Readarr, Bazarr, Seerr, qBittorrent, and Scopeo in `apps/projects/scopeo`); music-stack (Lidarr, Navidrome); monitoring
(Prometheus, Grafana, Alertmanager, Loki, Homepage alerts, `docs/monitoring-plan.md`); hardware (nodes, disks, NAS);
Ruilingen peer (own repo `cecedabro/ruilingen-portaal`, `apps/ruilingen/`; owner approval needed, see rules);
homelab-assistant (`apps/projects/assistant`: the terminal has full cluster rights, so owner approval for every change);
weatherstation and local AI agent peers (own repos; `apps/projects/weatherstation`, `apps/projects/ai-agent`, `apps/projects/dewdrop`,
`apps/projects/woodshed`, `apps/projects/scrum-agent`, `apps/projects/searxng`); sous-chef (own repo, `apps/projects/sous-chef`).

## How to make a change
1. `git pull --rebase --autostash`, read the app README and `docs/incidents/` for earlier cases.
2. Edit manifests/values under `apps/<group>/<name>/`; plain manifests must also be listed in `apps/kustomization.yaml`.
3. `scripts/check.sh` (renders `kubectl kustomize apps/`, lints YAML, checks READMEs, indexes, the rule block).
4. Add the change-log row (undo steps!), plus an incident file if it fixed something. Commit only your files.
5. Push to `main`; force a sync if in a hurry:
   `kubectl -n flux-system annotate gitrepository flux-system reconcile.fluxcd.io/requestedAt="$(date +%s)" --overwrite`
6. Verify: `kubectl -n flux-system get kustomization,helmrelease` all `True`, then the app's own check (its README).
Roll back with `git revert` (plus the undo steps in the change row); with `prune: false` also delete objects by hand.

## Token hygiene
Use the focused doc, not the whole architecture. Summarise logs, never paste more than a screenful.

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
