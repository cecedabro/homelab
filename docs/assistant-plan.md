# Homelab assistant plan: a small always-on model that explains the cluster

Status: **plan only, nothing built or deployed.** Version 2, 2026-12-22 (replaces the version of 2026-12-21, see git
history). What changed: it now follows the devbox pattern, promises less, and measures the model before anything is
built around it. Section 9 lists what the owner decides.

## 1. In short

A 4B model on the GTX 1070 in `k3s-gpu-01`, always on. **Scripts collect the facts, the model puts them into words,
and code checks what it says.** It explains alerts on the phone and answers "why is X down?". It starts read-only.
Fixes are fixed scripts that work without the model. Hard questions go to the PC model, on request.

## 2. What the devbox setup teaches

The devbox agent works because the harness is strict, not because the model is free to improvise. Same recipe here:

| Devbox / Dewdrop today | The assistant |
|---|---|
| One small task per fresh session | One question or alert per fresh session, no long memory |
| The harness decides "done" with `accept:` | Code decides if a fix worked (pod Ready, alert cleared) |
| Tests written before the code | A question set with known answers, written before the build |
| `.agent-protected` paths | Protected apps and actions have no tool at all |
| Max 3 attempts, then skipped | One attempt, then "I don't know" with the raw facts |
| Clear Source: the app researches, the model writes, quotes are checked word for word (`verify.py`) | Scripts gather, the model writes, quoted log lines and numbers are checked against the evidence |
| `/v1` gateway with chat before batch, model lease | Same gateway, with the 1070 as a second backend (`small`) |
| No Kubernetes token in the devbox | The model server gets none either; only the fact collector has a read-only one |

The devbox itself is **not** the assistant's home: it holds a GitHub token and runs agent-written code. It builds the
assistant through reviewed PRs, as it does for Dewdrop.

## 3. What to expect from a 4B model

| Job | Expectation |
|---|---|
| Turn an alert plus collected facts into two plain sentences | Good |
| Pick the right check from a list of about 8 | Good, with mistakes; code validates the choice |
| "What changed yesterday?" from git and the change log | Good, if the list is short |
| Point at the telling line in 50 log lines | Usually |
| Match a problem to an earlier incident file | Fair; keyword search does most of the work |
| Combine several causes, find a new root cause | Poor: use the PC model or a Claude session |
| Write manifests, choose commands, operate the cluster freely | No, not offered |

**Test against the five incidents on file** (my estimate, to be proven in phase 0):

| Incident | Would it have explained it? | Would it have fixed it? |
|---|---|---|
| qBittorrent no traffic (12-09) | Yes, with a `tun0` traffic check | No, protected (VPN) |
| Jellyfin cache full (12-12) | Partly: which volume and since when, not the setting behind it | No |
| Minecraft crash loop (12-12) | Yes, the log line says it | No, needed a config edit |
| Torrents without seeders (12-16) | Partly, needs seeder data | No, needed a choice of release |
| Seerr requests pending (12-21) | Yes, with a "pending requests" check | No, needed a rights change |

So the value is **knowing sooner and searching less**. Automatic healing would have fixed none of the five. It stays
in the plan as a small last step, not as the goal.

## 4. Hardware (measured 2026-12-22)

- GTX 1070, 8192 MiB, Pascal, driver 535 (CUDA 12.2). Peak use so far 904 MiB, peak load 86 %, 46 °C, from about 11
  hours of data that includes a synthetic encoder test. **Not yet a real 4K evening.**
- Node: 4 CPUs, 7.7 GiB RAM at 46 %, about 76 GiB free for Longhorn. Boot SSD is old, so the model file (about 3 GB) goes
  on a Longhorn volume. SMART alerts are live.
- **Model:** Qwen3.5 4B, 4-bit, 8k context: about 3.5 to 4 GB. The 9B would take about 6.5 GB and leaves
  Jellyfin little room, so it is only tried if the 4B fails the test.
- **Speed:** no measured 1070 figures found; calculators say 25 to 55 tok/s. Reading the prompt may be the slow part,
  so evidence is capped at about 3,000 tokens. Phase 0 measures both.
- **Server:** llama.cpp `llama-server`, image pinned to a CUDA 12 build. **CUDA 13 dropped Pascal**, so Renovate must
  not bump it blindly. Vulkan is the fallback.
- **Sharing:** same method as `gpu-exporter` (`runtimeClassName: nvidia`, no `nvidia.com/gpu` request), so Jellyfin
  keeps its claim. There is no memory isolation: if Jellyfin runs short, the assistant is what gets stopped.

## 5. How it fits together

```
Alertmanager ──┐
owner's chat ──┴─► assistant (read-only)
                     1. pick checks     alert: fixed map; question: the model picks from the menu
                     2. run checks      Kubernetes, Prometheus, git log, app APIs
                     3. write answer    gateway /v1 ─► small (1070) | coder (PC, only on request)
                     4. verify          quotes and numbers must be in the evidence
                     └─► ntfy (short) + internal page (full evidence)

fixer (separate pod, phase 4) ◄── "Fix it" button, or an allow-listed alert
```

- If the model is down, the alert still arrives with the raw facts. **Alertmanager keeps its direct path to ntfy**; the
  assistant only adds a second message.
- ntfy.sh is an outside service: messages there stay short, without log lines, names or addresses.
- **Chat:** a second, internal-only copy of Dewdrop with an `ops` profile. The public Dewdrop never gets these tools.
- **Code:** a folder `assistant/` in `local-ai-agent` (existing tests, image pipeline and loops). That repo is public,
  so test evidence is made up or cleaned. Manifests in `apps/projects/assistant/` here.

### The checks (all read-only)

`cluster_status`, `why_is_down(app)`, `recent_changes(since)`, `media_status` (queues, pending Seerr requests, `tun0`
traffic), `storage_status`, `backup_status`, `find_incident(words)`, `ask_big_model` (wakes the PC, asks first).

## 6. Safety

- **Read access:** get, list and watch on pods, events, nodes, workloads, jobs and Flux objects. Never Secrets. Pod
  logs only in listed namespaces; not `openbao`, not Ruilingen (user data; only its `/healthz` and pod status).
- **App keys:** the *arr apps have no read-only API keys, so only the fact collector holds them and its code can only
  send GET requests. The model never sees a key.
- **Logs and torrent names are untrusted text.** They can at worst cause a wrong sentence, because the pod that reads
  them cannot change anything.
- **No tool, ever:** volumes, backups, Secrets, OpenBao, RBAC, Ruilingen, qBittorrent, gluetun, network policies,
  Cloudflare, router, nodes, Flux settings, git pushes.
- The new ServiceAccounts and roles (phases 2 and 4) and OpenBao paths need the owner's yes at that moment.

## 7. Phases

Each phase stands alone; stopping after any of them leaves something useful or nothing to clean up.

**Phase 0: measure first (go / no-go).**
Write 40 test questions with fixed evidence and known answers, including the five incidents and some where "I don't
know" is right. Run the 4B temporarily on the 1070: speed, memory, and Jellyfin with a real 4K transcode at the same time.
*Go if:* right check in at least 90 %, no invented facts after verification, answer within 30 s, Jellyfin stays
smooth. *If not:* try the 9B; if that fails too, build phase 2 with plain text templates and no model.

**Phase 1: the model as a service.** `llama-server` on gpu-01, reachable only by the gateway; alias `small` in the
gateway; memory and speed on the GPU dashboard. Undo: remove the deployment and the alias.

**Phase 2: alert explainer (most of the value).** Alertmanager webhook, fixed map from alert to checks, short ntfy
message, full evidence on an internal page. Run two weeks; the owner marks each message useful or not.
*Continue if* most are useful.

**Phase 3: ask questions.** Internal Dewdrop with the `ops` profile and the menu above, plus "ask the big model".

**Phase 4: a few fixes, by button.** Separate `fixer` pod with fixed scripts, no model inside, rights only in the
namespaces it needs. First two: force a Flux reconcile, and restart one app from a short allow-list. The ntfy message links to
the internal page with the button. Every use is logged with undo steps.

**Phase 5: automatic fixes, only if earned.** A fix may run by itself after it was pressed by hand and right at least 5
times. Once per incident, at most 3 a day, verified afterwards, with an off switch. Otherwise it keeps asking.

**Later:** Loki, so "what happened at 03:00" can be answered (monitoring plan phase 7).

### Who builds what
As with Dewdrop: Claude writes the spec, tests, prompts, RBAC and network policies; the local agent fills in the
collectors, parsers and formatting in loops; the owner merges. The gateway change is a PR in `local-ai-agent`.

## 8. Risks

- **Confidently wrong answers:** the evidence is always shown; unverified quotes and numbers are removed.
- **Jellyfin stutters:** tested in phase 0; the assistant gives way.
- **Nobody reads it:** the two-week check after phase 2 decides whether to go on.
- **Same failure domain:** if gpu-01 or the control plane is down, the assistant is too. Alerts must not depend on it.
- **Ageing GPU:** Pascal support is ending; the image stays pinned and the model is replaceable behind its alias.

## 9. Decisions for the owner

1. Start phase 0? It needs a temporary GPU pod next to Jellyfin and one evening's 4K stream.
2. Chat as an internal Dewdrop copy (recommended), or Open WebUI (quicker, but without the checks on answers)?
3. Alert explanations on the existing ntfy topic (recommended), or a new one?
4. Which apps may be on the restart list in phase 4? Suggested: Homepage, SearXNG, Bazarr, Prowlarr.

## Not in scope

Editing manifests, merging PRs, voice, public access, or replacing Claude sessions for design and real debugging.
