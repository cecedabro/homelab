# Repo restructure plan: make the repo easy for agents (and you) to work in

Status: **plan only, nothing changed** (written 2026-12-21). Nothing in this plan moves a file that Flux
applies until its own step says so, and no step changes the running cluster.

## Goal

A new agent session (or you, six months from now) should be able to open the repo and, within a few minutes,
know: what runs where, how a change is made and checked, what must never be done, where the runbook for a
situation is, and who owns which area. Today that knowledge sits in chat history, memory files and a few long docs.

## 1. What the repo looks like today (checked 2026-12-21)

- `CLAUDE.md` is 11 lines: incident rule, change-log rule, restart rule, git rule, hand-made secrets rule.
  Good, but it tells an agent nothing about layout, ownership or safety limits.
- `README.md` is **out of date**: the hardware table lacks worker-03/04 and still lists `k3s-uwv-01/02`, the
  repo layout section says apps are "applied by hand with `helm upgrade` / `kubectl apply`" (Flux has applied them
  since 13 October), and the stack table omits Postgres, Flux and the Ruilingen setup.
- `docs/`: `architecture.md` (224 lines, one long file), `operations.md` (216 lines, a mixed runbook),
  `changes-2026-10.md` (226 lines, a **single file used for December too**, name says October), `incidents/`
  (good: README, TEMPLATE, 4 files), two plans (`music-stack-plan.md`, `monitoring-plan.md`), `z400-power-management.md`,
  `maintenance/` (README plus one stray txt).
- `apps/`: 40+ folders, 177 files, each its own style. Only 9 apps have a README (bazarr, lidarr, navidrome,
  prowlarr, radarr, seerr, ai-agent, open-webui, plus incidents/maintenance). `apps/kustomization.yaml` is a long
  hand-kept list of what Flux applies; helm values and one-off helpers live next to the manifests.
- Four top-level folders for infrastructure: `cluster/` (one MetalLB file), `clusters/homelab/` (Flux
  bootstrap and the `apps` Kustomization), `infrastructure/longhorn/` (one values file), `apps/` (everything else,
  including cert-manager, traefik, metallb, openbao, external-secrets which are infrastructure too).
- `scripts.cli` is a text file of loose kubectl commands. `.DS_Store` files are tracked under `cluster/` and
  `infrastructure/` despite the ignore rule.
- Flux: one Kustomization `apps` over `./apps`, `prune: false`, so deleting a file from git does not delete the object.
- No `.github` folder, no CODEOWNERS, no validation in CI (a broken manifest only shows up in Flux).
- Cross-session knowledge also lives in the Claude memory folder (outside the repo), which only this checkout's
  user account sees.

## 2. Principles (why the plan looks the way it does)

1. **Agents read files, not history.** Anything that matters must be in the repo, short, and findable from the
   first file they open. A chat note or memory entry is a pointer, never the only copy.
2. **One entry point, many small docs.** A root `AGENTS.md`-style guide stays short (an agent loads it every
   session, so every line costs tokens) and links to focused docs. Long single files like `operations.md` get
   split by task so an agent loads only what it needs.
3. **Rules are written as commands with reasons.** "Do X, because Y happened" survives better than a vague
   preference, and lets an agent judge edge cases.
4. **Safe by default.** The guide states what needs the owner's yes (deleting volumes, OpenBao, DNS and
   Cloudflare, secrets, anything outward-facing) so agents stop and ask instead of improvising.
5. **Moving files that Flux applies is the risky part.** Docs and READMEs can change freely. Folder renames
   under `apps/` change Flux paths and Kustomization lists, and `prune: false` means a bad move can leave old
   and new objects both live. So docs come first and folder moves are optional, last, one at a time.
6. **Fewer places to look.** Merge the three overlapping infrastructure folders over time, but only after the
   docs make the current layout understandable.
7. **Check mechanically what can be checked.** A small validation script and CI catch broken YAML and missing
   index entries before Flux does.

## 3. Target structure

```
homelab/
  AGENTS.md            short entry point for agents (CLAUDE.md points to it or contains the same)
  CLAUDE.md            keeps the existing rules, adds: read AGENTS.md first
  README.md            human overview, kept current (nodes, stack, layout, links)
  docs/
    README.md          index of all docs, one line each, and who owns what
    architecture/      split of architecture.md: network, storage, secrets, apps, gitops, monitoring
    runbooks/          one file per situation (see below)
    incidents/         unchanged (README, TEMPLATE, dated files)
    changes/           changes-YYYY-MM.md per month (history stays; new months start new files)
    plans/             music-stack-plan.md, monitoring-plan.md, this file, HA control plane, RAID
    decisions/         short ADRs: why Postgres per app, why no operator, why Longhorn replicas = 3, etc.
    hardware/          node inventory, z400 power notes, disk health snapshots
  apps/<name>/         unchanged paths; every app gets a README.md in a fixed template
  clusters/homelab/    Flux bootstrap (unchanged path, other folders merged in later)
  scripts/             real scripts (drain, restore drill, health check); replaces scripts.cli
  .github/             CI validation, PR template, CODEOWNERS (optional)
```

Runbooks to write (each: when to use, prerequisites, exact commands, how to verify, how to undo, linked incidents):
after a power cut or reboot (OpenBao unseal), restart an app (plain manifest vs Helm), add or replace a node,
drain and maintain a node, restore a Longhorn volume or a Postgres dump, rotate or add a secret in OpenBao,
add a new app (the checklist: manifest, kustomization entry, NetworkPolicy, ExternalSecret, ingress,
Homepage entry, backup labels, README, change-log row), add a hostname (Cloudflare, Traefik), force a Flux
reconcile and debug a failing Kustomization, handle a full disk, handle a stuck volume.

## 4. The per-app README template

Every `apps/<name>/README.md` has the same headings so an agent can find things:
purpose and URL, owner area (media, ruilingen, monitoring, ...), how it is deployed (Helm via Flux or plain
manifests), namespace and node pinning, storage and whether it is in the Longhorn backup group, secrets and where
they live in OpenBao, network policy notes, how to restart it, dependencies, known gotchas with links to
incidents, how to verify it works. Existing READMEs (Bazarr, Radarr, ...) are kept and only reshaped.

## 5. Agent rules to put in `AGENTS.md` (draft content)

- Orientation: what the cluster is (nodes, k3s, Flux, GitOps), where each doc lives, which area sessions exist
  and what each owns (main infrastructure chat, media-stack, music-stack, hardware, monitoring, Ruilingen peer,
  weatherstation peer). Shared checkout rule: stage only your own files, never `git add -A`.
- Always: `git pull --rebase` before pushing; Flux commits to main; read `docs/incidents/` and `git log --grep`
  before investigating; write the incident file and the change-log row with undo steps; say in the log when a
  secret was made by hand.
- Needs the owner's yes (ask first): deleting PVCs, volumes, backups or namespaces; anything touching OpenBao,
  Cloudflare, DNS or the router; changing network policies broadly; restarting nodes; spending money; sending
  anything outside the cluster; merging peer PRs. Never paste secrets, unseal keys or tokens in chat or git.
- Never: `helm upgrade` an app Flux manages; `rollout restart` a plain-manifest pod (use `kubectl delete pod -l
  app=<name>`); repeated pod deletes on Longhorn volumes; commit `.env` or key files.
- How to verify: the exact checks after a change (Flux status, pods, Homepage, alerts) and how to roll back.
- Where to put plans, incidents, decisions, and how to name them.
- Token hygiene: prefer the focused runbook over loading architecture; summarise, do not paste large logs.

## 6. Phases

Each phase is one commit (or a few small ones). Phases 1 to 3 touch only documentation and are safe to do now.

### Phase 1: truth and entry point (about 1 h, no risk)
- Fix `README.md` (nodes, stack, layout, Flux) and add `AGENTS.md`; keep `CLAUDE.md` rules, add a pointer.
- Add `docs/README.md` index. Move nothing yet.
- Done when a fresh agent can answer "what runs on which node" and "how do I make a change" from the first two files.

### Phase 2: docs by task (about 2 to 3 h, no risk)
- Split `operations.md` into `docs/runbooks/*`, keep `operations.md` as an index with the old anchors so links
  do not break. Split `architecture.md` by layer into `docs/architecture/`, leave a short overview.
- Rename `changes-2026-10.md` handling: from now on `docs/changes/changes-YYYY-MM.md`; keep the old file's name
  or leave a stub, because many incident files and commit messages link to it. Decide the link strategy first.
- Write the new-app and new-node checklists as runbooks.

### Phase 3: per-app READMEs and decisions (about 3 h, no risk)
- Template README for all 40+ apps (start with the ones that have none: ruilingen, ruilingen-test, jellyfin,
  qbittorrent, sonarr, readarr, grafana, prometheus, openbao, traefik, longhorn, minecraft, weatherstation,
  woodshed, scrum-agent, nextcloud).
- Write a handful of ADRs for decisions already made (Postgres per app without an operator, Longhorn replica
  count, MetalLB over ServiceLB, Flux with `prune: false`, one OpenBao).

### Phase 4: tooling and checks (about 2 h, low risk)
- Replace `scripts.cli` with `scripts/` (drain, health check, restore drill); remove tracked `.DS_Store`.
- A `scripts/check.sh` and a GitHub Action: kustomize build of `apps/`, YAML lint, "every folder in `apps/`
  has a README and every file Flux applies is in `apps/kustomization.yaml`", incident index matches files.
- PR template with the checklist (change-log row, incident file, undo steps).

### Phase 5 (optional, higher risk): folder consolidation
- Merge `cluster/` and `infrastructure/` into `clusters/homelab/` (or `infrastructure/`) and group `apps/` into
  `apps/media/`, `apps/platform/`, `apps/ruilingen/`... Only if you want it, because every move touches Flux
  paths. Do it one app at a time, with `kubectl diff` before each, and check nothing is applied twice (prune is
  off, so old objects stay). Expect real work and a few review rounds; the docs phases already give most of the
  benefit.

### Phase 6: keep it true
- A short "docs health" check in the monthly maintenance runbook: README versus `kubectl get nodes`, index versus
  files, stale plans moved to `plans/done/`.
- Mirror the useful parts of the Claude memory folder into repo docs so a fresh checkout has them.

## 7. Risks and cautions

- Link rot: incident files, commit messages and the change log link to `docs/operations.md`,
  `docs/architecture.md` and `docs/changes-2026-10.md`. Keep stubs or redirects, check links with a script.
- Several sessions share this checkout and one (music stack) has uncommitted edits right now. Do doc phases in
  small commits that stage only their own files, or wait for a quiet moment.
- A long `AGENTS.md` costs tokens in every session: keep it under about 150 lines, move detail into runbooks.
- Over-structuring: 40 READMEs nobody updates are worse than 10 that are right. Keep the template short and make
  the CI check light.
- Phase 5 can create duplicate live objects; do not start it without an explicit yes and a rollback note.

## 8. Success criteria

- A fresh session with no chat history completes a typical task (add a small app, restart a stuck pod, restore a
  Postgres dump in a scratch DB) using only the repo docs, without asking the owner for basic facts.
- README, node tables and the stack list match the live cluster.
- Every app folder has a README, every runbook has verify and undo steps, CI passes on a clean checkout.
- New plans, incidents and decisions land in the right folder without being told.

## 9. Decisions for the owner

1. Do docs phases 1 to 4 now, and is a folder consolidation (phase 5) wanted at all?
2. One `AGENTS.md` that `CLAUDE.md` points to, or keep everything in `CLAUDE.md`?
3. Keep `docs/changes-2026-10.md` as is and start `docs/changes/` for new months, or split the history by month?
4. CI on GitHub (needs Actions enabled) or only a local `scripts/check.sh`?
5. Which actions always need your yes (the list in section 5 is a draft: add or remove items)?
6. Should the weatherstation and AI-agent repos get the same treatment later?
