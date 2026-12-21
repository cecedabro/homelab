# Homelab assistant plan: an always-on helper that explains and carefully heals the cluster

Status: **plan only, nothing built or deployed** (written 2026-12-21). Every cluster change in it is logged in
`docs/changes/changes-YYYY-MM.md` with undo steps; secrets made by hand are not in git. Section 11 lists what
the owner has to decide.

## 1. Goal and what it is not

An assistant that is **always on and always available**, on the GTX 1070 in `k3s-gpu-01`, that can:
- answer "why is X down?" and "what changed yesterday?" with evidence;
- do a small set of safe tasks through fixed tools (for example add an album, retry an import);
- **heal known failures** with prepared runbooks, and tell the owner about everything else.

It is not an engineer: it does not edit manifests, does not invent commands, and never touches the must-ask
list (section 7). The big PC model (RTX 3080 Ti) is an optional "think harder" toggle, because the PC is often
off (gaming, school, agent loop).

## 2. What already exists (checked 2026-12-21)

| Piece | State | Reuse |
|---|---|---|
| GPU on gpu-01 | GTX 1070 8 GB; Jellyfin peak so far 254 MiB (thin sample, gpu-exporter running since 2026-12-21); node boot SSD 7 years old, 94 % wear indicator, 108 GB root | model host; keep model files on a Longhorn volume, not the boot disk |
| Gateway | `agent-status` (Tailscale only): `/v1` OpenAI-style gateway, request queue (chat before agent work), model lease, wake-on-LAN waker, status page | add the 1070 as default backend and the PC as "deep" backend |
| Dewdrop | FastAPI chat app, tool calling built in, profiles and rights (`chat`, `evidence`, `admin`), public via Cloudflare | reuse the chat engine, **not the public instance** |
| Open WebUI | runs, still points at a dead Ollama address | quicker alternative front end (supports tool servers) |
| Devbox + agent loop | OpenCode in `devbox-0`, judged tasks, PRs reviewed by the owner, no ServiceAccount token, restricted egress | builds the tool code via PRs; **never hosts it** |
| Alertmanager + ntfy | 12 alert rules, critical and normal topic | trigger for the healer |
| Monitoring rollout | Grafana dashboards, GPU exporter, SMART exporter in progress | data source for tools |
| Incident docs, change log, `AGENTS.md` | rules, index, timeline | source for "what changed" and for drafting incident files |
| Logs | not kept | needs Loki (monitoring plan phase 7) for log history |

## 3. Architecture

```
 owner / phone                       Alertmanager
   |                                      |
 internal chat UI  -----------------> assistant-gateway (own namespace, own ServiceAccount)
 (Tailscale/LAN only)                     |  - tool server (read tools, safe actions, confirm actions)
                                          |  - healer (runbook runner, rate limits, circuit breaker)
                                          |  - audit log + ntfy notifier
                                          v
                              model router (existing /v1 gateway)
                               default: llama.cpp on gpu-01 (4B, resident)
                               deep:    PC model (wakes the PC, warns if GPU busy)
```

Rules that hold the design together:
1. **The model only picks from a menu.** It chooses a tool or runbook and fills arguments; the service validates
   them. The model never gets a shell, `kubectl`, manifests or API keys.
2. **Healing is deterministic.** A runbook is a script written and reviewed by humans. The model may select it,
   explain it and report on it; it cannot change it.
3. **Enforcement lives outside the model**: read-only RBAC, NetworkPolicy, per-app scoped keys, argument
   allow-lists, rate limits. A prompt cannot talk past them.
4. **Tool output is data, never instructions** (logs, torrent names and release titles can contain injected text).
5. **The chat UI is internal only.** No public hostname, no Dewdrop family users.
6. **The code lives in git and reaches the cluster through Flux**, like everything else. Agent PRs are merged by
   the owner.

## 4. Tools (the menu)

Keep the menu short: small models degrade beyond about 10 to 15 tools. Prefer a few high-level tools that run
several checks and return one summary.

| Tier | Tool | Purpose |
|---|---|---|
| Read | `cluster_status()` | nodes, pods not ready, restarts 24 h, firing alerts |
| Read | `why_is_down(app)` | pod status, events, last logs, volume and VPN checks, recent changes for that app, one summary |
| Read | `recent_changes(since)` | `git log`, Flux events, change-log rows, incident files |
| Read | `metrics(query)` | named, prepared Prometheus queries (not free PromQL at first) |
| Read | `media_status()` | *arr queues, qBittorrent state, Jellyfin sessions, indexer health |
| Read | `backup_status()` | last Longhorn, k3s, B2 and Postgres dump results |
| Safe action | `restart_pod(app)` | allow-list of plain-manifest, non-protected apps; documented command |
| Safe action | `flux_reconcile()` | force reconcile (the documented annotation) |
| Safe action | `retry_import(app, id)` / `search_missing(app)` | *arr API, scoped key |
| Safe action | `add_album(artist, album)` | fixed Lidarr and Prowlarr steps, shows what it chose |
| Safe action | `notify(text)` | ntfy |
| Confirm | `bulk_search(...)`, `remove_from_queue(...)` | owner clicks yes in chat first |
| None | manifests, volumes, secrets, OpenBao, Cloudflare, Ruilingen, VPN and torrent routing, nodes | no tool exists |

## 5. The healer

- **Trigger:** an Alertmanager webhook (labels carry alert name, namespace, pod), plus a slow periodic check.
- **Flow:** alert, gather facts (read tools), match a runbook by alert name and conditions, run it only if it is
  on the auto-fix allow-list and within limits, verify the result after a wait, then notify with what happened.
  Otherwise: notify with the diagnosis and propose the runbook (owner confirms).
- **Levels per failure type:** L1 notify only; L2 auto-fix (allow-list); L3 ask first. New runbooks start at L1
  and are promoted after they have been right several times.
- **Limits:** at most 3 auto actions per hour per target and 10 per day overall; a circuit breaker stops a
  runbook that fires again within 30 minutes of its last fix; never act while a Flux reconcile or a node drain is
  in progress; a global kill switch (`ConfigMap` flag or `touch` file) turns healing off.
- **First runbooks (from real incidents, see `docs/incidents/`):**
  1. Stuck Longhorn volume: scale the deployment to 0, wait for `detached`, scale back (documented procedure).
  2. Flux Kustomization or HelmRelease not ready: force reconcile once, then notify with the error.
  3. Failed Job or Evicted pods piling up: remove old failed pods of known CronJobs (age over 7 days).
  4. Plain-manifest pod CrashLooping with a known benign cause: `delete pod -l app=...` once.
  5. Prometheus or Grafana down after a node reboot: wait, then restart once.
- **Explicitly not auto-healed:** OpenBao sealed (owner unseals), qBittorrent or VPN problems (notify only,
  never re-route traffic), anything on Ruilingen, volume replica problems, node failures, backups failing.
- **Records:** every action writes an audit entry and a change-log row (category `[auto-heal]`) and drafts an
  incident file from the template for the owner to review. A weekly summary goes to ntfy.

## 6. Model and hardware

- **Default model:** a 4B instruct model with good tool calling at 4-bit, resident in VRAM (~3 GB). Candidate
  families: Qwen3 class; check what is current when building. Move to an 8B (~5 to 6 GB with context) only if the
  answers on the test set are not good enough and Jellyfin still has headroom.
- **Runtime:** llama.cpp server on gpu-01, context 8 to 16k with quantised KV cache, model files on a Longhorn
  volume.
- **Sharing the GPU:** first try the approach the GPU exporter already uses (NVIDIA runtime class without
  requesting `nvidia.com/gpu`), so Jellyfin keeps its GPU request. Fallback: device-plugin time-slicing (a
  cluster change, no VRAM isolation). Either way: watch Jellyfin's transcodes after the change.
- **Gate before sizing:** one week of GPU data covering a 4K tone-mapped stream. If Jellyfin ever peaks above
  ~3 GB, the 4B stays and the 8B is dropped.
- **Deep toggle:** the gateway routes "deep" questions to the PC model; it wakes the PC, shows "waking up" and
  refuses politely while the CV stack or an agent loop holds the GPU.
- **Watch the host:** gpu-01's boot SSD is old. SMART alerts (monitoring phase 3) must be live before this goes
  on that node.

## 7. Safety model (matches the owner's must-ask list)

- No tool exists for: deleting pods that matter, volumes, backups, namespaces or apps; RBAC, ServiceAccounts,
  privileged pods, pins; anything that interacts with Ruilingen (read-only checks of `/healthz` and status are
  allowed); anything that lets torrent traffic bypass the VPN, plus qBittorrent, VPN sidecar and `tun0` settings;
  OpenBao and secrets; Cloudflare, DNS, router, Tailscale; node actions; Flux `prune`; git pushes of manifests.
- RBAC: a ServiceAccount with read-only access (get, list, watch on pods, events, nodes, Flux objects, jobs) plus
  `delete pods` and `patch deployments/scale` only in the namespaces and for the names on the allow-list.
- NetworkPolicy: the gateway may reach only the Kubernetes API, Prometheus, Alertmanager, the *arr APIs, Jellyfin,
  qBittorrent read API, ntfy and the model backends.
- Keys: one scoped key per app, stored in OpenBao via ExternalSecrets; never shown to the model.
- Prompt injection: tool output is truncated, labelled as data, and never allowed to select tools by itself;
  the model's tool choices are validated by code (argument allow-lists).
- Every answer lists the tools it called; every action is in the audit log; the owner can read both in the UI.
- Kill switch and "read-only mode" flag, both reachable from the owner's phone.

## 8. Phases

Each phase is its own commit (or PR) and change-log row, and safe to stop after. Work in a fresh session; the
session asks the owner its questions directly.

### Phase 0: spec and decisions (about 2 h, no cluster change)
- Write `docs/assistant-spec.md` from this plan: exact tool signatures, runbook list with levels, allow-lists,
  RBAC and NetworkPolicy drafts, audit log format, test questions. Owner approves before any build.
- Mine `docs/incidents/` and the change log for real failures to seed the runbooks and the test set.

### Phase 1: read-only assistant (about 1 day)
- `apps/assistant/` (namespace, ServiceAccount, read-only RBAC, NetworkPolicy, gateway deployment).
- Read tools and the internal chat UI (Open WebUI repointed, or a Dewdrop-engine instance on a Tailscale-only
  hostname); decide in Phase 0.
- Model: the PC model through the existing gateway at first (works today, wakes on demand), so tools and UI can
  be tested before the 1070 is involved.
- Done when: 20 to 30 test questions answered correctly with the right tool calls, and no write path exists.

### Phase 2: the 1070 always-on model (about half a day, medium risk)
- Deploy llama.cpp on gpu-01 sharing the GPU; Longhorn volume for the model; route "default" to it.
- Verify Jellyfin transcodes still work during and after; check VRAM peaks on the dashboard.
- Done when: the test set passes on the 4B (or 8B), and Jellyfin is unaffected for a week.
- Undo: remove the deployment and revert the router default.

### Phase 3: safe actions (about 1 day)
- `restart_pod`, `flux_reconcile`, `retry_import`, `search_missing`, `add_album`, `notify`, each with
  argument validation, rate limits and tests. Confirm flow in the UI for the confirm tier.
- Done when: each action works on a test target and is audited; limits are proven by tests.

### Phase 4: the healer (about 1 to 2 days)
- Alertmanager webhook receiver, runbook runner, circuit breaker, kill switch, change-log and incident drafts.
- Start with runbooks 1 to 3 at **L1 (notify only)** for a week, then promote the ones that were right to L2.
- Done when: a simulated failure on a test copy is detected, explained and (L2) fixed once, with verification.

### Phase 5: deep toggle and PC integration (about half a day)
- Router "deep" path with wake handling and a busy-GPU message; priority lane so ops questions are not stuck
  behind agent loops; a speed check after wake.

### Phase 6: keep it healthy
- Dead-man switch: an external check that the assistant and the alert path are alive.
- Weekly digest; review audit log and false positives monthly; add runbooks only from real incidents.
- Log history: Loki (monitoring plan phase 7) so "what happened at 03:00" works.
- Evaluate on the test set whenever the model changes.

## 9. Dependencies and order

- Needs: monitoring phases 1 to 3 (dashboards, GPU data, SMART alerts on gpu-01) before Phase 2.
- Helpful: Loki, the Alertmanager dead-man switch.
- Coordinates with: the repo restructure (the new `apps/` layout, `AGENTS.md` rules), the music and media
  sessions (the *arr API keys and app names), the weatherstation/AI-agent chats (gateway and Dewdrop changes live
  in `~/local-ai-agent`; the gateway change is a PR there).

## 10. Risks

- Wrong or overconfident answers: always show the tool outputs used; test set; "I don't know" is allowed.
- Auto-heal loops or making things worse: limits, circuit breaker, verification, kill switch, start at L1.
- Prompt injection through logs or release names: data labelling, validation in code, tiny tool surface.
- VRAM contention with Jellyfin: gate on measurements, 4B first, time-slicing only if needed.
- Single points of failure: gpu-01 and the single control plane; dead-man switch outside the cluster.
- Old SSD under gpu-01: SMART alerts first, model files on Longhorn.
- Scope creep: new tools only from real needs; every tool needs a test and an owner-approved tier.

## 11. Decisions for the owner

1. Front end: Open WebUI (quick) or a Dewdrop-engine instance on a Tailscale-only hostname?
2. Which failures may be auto-healed (L2) from day one, if any? Suggested: none, start at L1 for a week.
3. Is the allow-list in section 5 and the "no tool exists" list in section 7 right?
4. Should the assistant's notifications use the existing ntfy topics or a new one?
5. 4B first and 8B only if needed, or go straight to the 8B?
6. Is the PC "deep" toggle wanted in the first version, or later?
7. Who owns it: a new area session (suggested) with the weatherstation/AI-agent chats for the gateway part?

## Not in scope

Editing manifests or merging PRs by the assistant, voice interfaces, public access, replacing the Claude sessions
for design and review work.
