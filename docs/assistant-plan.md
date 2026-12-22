# Homelab assistant plan: control the cluster from your phone, with your own AI

Status: **phase 0 (test) done, result: go. Nothing is deployed.** Version 3, 2026-12-22, after the owner's answers.
Test results: [assistant-phase0/README.md](assistant-phase0/README.md). Earlier versions are in the git history.

## 1. Goal

A model that runs in the cluster itself (GTX 1070, `k3s-gpu-01`, always on) and lets the owner **see and control the
homelab remotely without a third-party AI**. It may do risky things too, but only through fixed tools, and the riskier
the thing, the more the owner has to do by hand.

The one rule everything follows from:

> **The model can ask. Only the owner can approve. Only the executor can act.** These are three separate programs, and
> no text the model reads or writes can turn one into another.

## 2. What the test showed (2026-12-22)

- **Qwen3.5 9B fits:** 5.2 GB of 8 GB, answers in 2 to 5 s, picked the right action from 30 tools in 20 of 20
  requests. A 4K transcode next to it still ran at 2.5x, two at 1.9x each. The GPU reached 82 °C, so watch it.
- **The model cannot be the guard.** Both sizes called a tool for `ruilingen` and `qbittorrent` although those names
  were not allowed. The 4B tried to reboot the control plane because a log line told it to.
- Use the Vulkan image. The CUDA image does not work with driver 535 and silently falls back to the CPU.

## 3. How it fits together

```
 your phone (Tailscale)
   |                              |
   | chat                         | approve: tap / Face ID / type
   v                              v
 TERMINAL (chat + 9B)  --asks-->  GATE  --signed ticket-->  EXECUTOR  -->  cluster, apps
   |  no rights at all              |  sets the layer          only pod with write rights,
   |                                |  writes the card         checks the ticket again
   +--> READER (look tools)         |
        read-only rights            +--> audit log, ntfy "please look"
```

| Part | Can | Cannot |
|---|---|---|
| **Terminal** (chat, model) | talk, call look tools, file a request | approve, execute, reach the executor |
| **Reader** | read pods, logs, metrics, app status | change anything, read Secrets |
| **Gate** | decide the layer, show the card, check the approval | execute |
| **Executor** | run one fixed script per approved ticket | accept anything without a valid ticket |

## 4. The layers

**What you do per layer:**

| Layer | You do | Example |
|---|---|---|
| **0 Look** | nothing | status, logs, "why is X down?", what changed |
| **1 Routine** | ask for it in your own message | search missing episodes, rescan Jellyfin, sync Flux |
| **2 Button** | tap Approve on the card | restart, stop, start, scale, roll back or update an app |
| **3 Face ID** | tap, then your passkey (Face ID) | restore a backup, reboot a worker node, restart qBittorrent |
| **4 Hands on** | open a 10-minute window with Face ID, **type the name**, Face ID again, then a 60 s countdown you can cancel | delete a volume, change VPN settings, restore the Ruilingen database |

**The layer is the highest of three things**, worked out by code:

1. **The action** (table above).
2. **The component:**

| Group | Members | Lowest layer for any change |
|---|---|---|
| Free | homepage, searxng, bazarr, prowlarr, flaresolverr, readarr, open-webui, exporters | the action's own |
| Used at home | jellyfin, seerr, sonarr, radarr, lidarr, navidrome, nextcloud, minecraft, dewdrop, woodshed, weatherstation, scrum-agent, hva, portfolio, devbox | 2 |
| Holds things up | qbittorrent with its VPN, grafana, prometheus, alertmanager, loki, portainer, cloudflared, worker nodes, Flux, ruilingen-test | 3 |
| Critical | **ruilingen**, openbao, external-secrets, longhorn, traefik, metallb, cert-manager, `k3s-cp-01`, `k3s-gpu-01`, network policies, VPN and torrent settings, any Secret, any volume or backup | 4 |

3. **The moment.** One layer higher if someone is streaming from the app, the last backup is older than 24 hours and data
   is involved, or it is the third change within 10 minutes. Circumstances only ever raise a layer.

An app or action that is not in the lists is **layer 4 by default**, so forgetting one is safe. The lists live in
one file in git; changing them is a reviewed commit, never something the assistant can do.

## 5. What makes the button trustworthy

1. **The card is written by code, not by the model.** It shows the exact action, what it affects now ("2 people are
   watching", "last backup 4 h ago"), what will be lost, and how to undo it. The model's reason is shown apart,
   labelled as the model's words.
2. **The card lives on its own page and address.** The terminal can only print plain text: no links, buttons or
   HTML. So the model cannot draw a fake card or a fake button.
3. **Face ID signs that one action.** The passkey challenge is a fingerprint of the exact request (tool, target,
   values). Change one character and the signature is worthless. For layers 3 and 4 the executor verifies it
   itself, so even a hacked chat page or gate cannot forge an approval.
4. **A ticket works once, for 5 minutes,** and only if the target has not changed since you saw the card.
5. **Reading makes it careful.** As soon as the model has read logs, titles or other outside text in a conversation turn,
   layer 1 needs a button too. A hidden instruction can then at most produce a card that you refuse.
6. **The cluster refuses too.** The executor has rights only in listed namespaces, and a Kubernetes
   `ValidatingAdmissionPolicy` rejects its requests on protected objects unless they come from the layer 4 account. A bug
   in our own code then still hits a wall.
7. **"Keep this?"** After a change such as a scale, rollback or VPN setting, the executor checks the app and asks to keep
   it. No answer in 5 minutes, or an unhealthy app, puts the old state back, like a monitor resolution change.
8. **Safety copy first.** Layer 4 actions on data take a snapshot or backup first and stop if that fails.
9. **Lock button.** One tap on the phone blocks every action at once. Unlocking takes Face ID.
10. **ntfy only says "look at your phone page".** It never carries an approve button, because anyone who knows the topic
    could press it.

### No tool, not even with a button
Everything else can get a tool, but these four cannot be made safe by a button:
- **Showing secret values,** unseal keys or the root token in chat. Tools may *use*, re-sync or replace a secret; the value
  never passes through the model. You type unseal keys into OpenBao yourself.
- **The assistant's own guard rails:** its rights, the layer list, the gate, the audit log.
- **A free command line** or free-form `kubectl`.
- **Torrents outside the VPN.** VPN server and settings can be changed at layer 4; the tool afterwards checks that traffic uses `tun0`,
  and stops qBittorrent if not.

## 6. The tools

Each tool is a small script with fixed values to choose from, a preview, a check afterwards, an undo and tests.

- **Look:** `cluster_status`, `why_is_down`, `app_logs`, `recent_changes`, `media_status`, `storage_status`,
  `backup_status`, `find_incident`, `ask_big_model` (wakes the PC, so it asks first).
- **Layer 1:** `flux_sync`, `search_missing`, `scan_library`, `pause_downloads`, `add_movie`, `add_album`.
- **Layer 2:** `restart_app`, `stop_app`, `start_app`, `scale_app`, `rollback_app`, `update_app`, `approve_request`,
  `blocklist_release`, `run_backup`, `mute_alerts` (never the critical ones).
- **Layer 3:** `restore_app` (into a new volume first), `drain_node`, `reboot_node` (workers), `restart_vpn`.
- **Layer 4:** `delete_volume`, `restore_over_live`, `ruilingen_restart`, `ruilingen_restore`, `change_vpn`,
  `replace_secret`, `reboot_control_plane` (last, if ever: it takes the assistant down and seals OpenBao).

**Flux would undo live changes** such as "stop" or "scale". Temporary changes therefore pause Flux for that one object
(annotation `kustomize.toolkit.fluxcd.io/reconcile: disabled`) with a reminder after 24 hours. Lasting changes
become a pull request that the owner merges; the assistant gets no key that can push to `main`.

## 7. The terminal

An internal-only app that reuses Dewdrop's engine and passkeys, with its own look: dark, monospaced, a blinking prompt,
and every step visible, so it feels like the local machine it is.

```
cedric@homelab:~$ why is bazarr down?
  > why_is_down bazarr ............ ok 1.2s
  > find_incident "locked" ........ 1 match
Bazarr runs but is not ready: its database is locked. A restart fixed this before.

cedric@homelab:~$ restart it
  > request #41 restart_app bazarr   layer 2   waiting for you
  > approved 01:12, done, healthy after 14s

[ qwen3.5-9b | k3s-gpu-01 | 61 C | 5.2/8 GB | unlocked ]
```

- Reached over Tailscale or at home only. Single user. Separate from the public Dewdrop: other address, other data.
- Alerts arrive on the existing ntfy topic; tapping one opens the terminal with that alert loaded.
- Evidence is always one tap away, because the model's second sentence is sometimes sloppy.
- If the model is down, a plain menu offers the same tools with the same layers.

## 8. The model

- Qwen3.5 9B (Q4_K_M), llama.cpp Vulkan image, pinned; 8k context; model file on a Longhorn volume; reachable only through the
  existing `/v1` gateway as `small`. The PC model stays `coder`, on request.
- Shares the GPU without claiming it, like `gpu-exporter`. Health check fails if it runs on the CPU. One warm-up
  request after each start.
- One question per fresh session with a short memory; tools offered per topic, not all 30 at once.
- Alerts: GPU above 85 °C, and memory above 7.5 GB. If Jellyfin runs short, the assistant is stopped first.

## 9. Phases

Rights grow only after the phase before has proven itself. Each phase ends with the owner trying it.

| Phase | What | Done when |
|---|---|---|
| 0 Test | speed, memory, tool choice, Jellyfin | **done 2026-12-22, go** |
| 1 Model | 9B as a service behind the gateway | one week without a Jellyfin complaint |
| 2 Look | reader, terminal, alert explanations | 40 test questions pass; owner finds it useful |
| 3 Gate | gate, cards, passkey, lock, audit log, with **fake tools that do nothing** | 100 attack attempts, 0 get through |
| 4 Layers 1 and 2 | everyday tools, "Keep this?", admission policy | each tool tested on a test app, undo proven |
| 5 Layer 3 | restore, node work, VPN restart | each one rehearsed once together |
| 6 Layer 4 | one tool at a time, only when wanted | rehearsed on a scratch copy; Ruilingen on `ruilingen-test` first |
| 7 Automatic | layer 1, and restarts of "free" apps, after 5 correct uses by hand | once per incident, 3 a day at most, off switch |

**The attack set (phase 3)** covers hidden instructions in logs, film titles and incident files, replayed and altered tickets,
expired cards, fake cards in chat, and two requests at once. It runs in CI for ever after.

### Who builds it
- **A separate Opus session** owns the build. It writes the spec, gate, executor, passkey checks, rights, admission policy and attack
  set itself.
- **The local agent** fills in look tools, parsers, previews and formatting in loops, as it did for Dewdrop and Scopeo.
- **The owner** merges, and says yes to each new set of rights (new roles, OpenBao paths, node access).
- Code in `~/local-ai-agent` under `assistant/`; manifests in `apps/projects/assistant/`. That repo is public, so no
  real logs, addresses or layer details of the live cluster in it.

## 10. Risks

- **Approving on autopilot.** The biggest risk is a tired tap. Hence few cards, clear previews, and typing at layer 4.
- **A lost phone.** Actions from layer 3 up need Face ID; Tailscale access for that phone can be revoked. Keep a second passkey on the Mac.
- **A bug in the gate.** Covered by the executor's own check, the admission policy and the attack set.
- **The cluster itself is down.** Then so is the assistant. Direct alerts to ntfy stay, and `kubectl` from the Mac
  remains the emergency route.
- **Other people.** Ruilingen actions always show how many people are affected and suggest a quiet hour.
- **Ageing GPU.** The model sits behind an alias and can move to other hardware.

## 11. Decided by the owner (2026-12-22)

- Start with a test, then build in a separate Opus session.
- An internal copy of Dewdrop with a terminal look.
- Alert explanations on the existing ntfy topic.
- Risky actions are allowed, only through tools with an approval enforced in code, in layers that ask for more as
  the risk grows. This includes Ruilingen, VPN settings, secrets and volumes, at the highest layer.

Still open: whether the layer lists in section 4 are right, and the "no tool" list in section 5.

An approval in the gate counts as the owner's yes from the must-ask list in `AGENTS.md`, for that one action only. That
sentence is added there when phase 4 starts.
