# Homelab assistant plan: a terminal and a local AI on your phone

Status: **phase 1 (terminal) and phase 2 (the assistant that looks) are live since 2026-12-23, phase 3 (web search, documentation, changes with a card) since 2026-12-24.** Version 4, 2026-12-23. Phase 0 (model test) is done:
[assistant-phase0/README.md](assistant-phase0/README.md). Version 3 (five approval layers, Dewdrop copy) is in the git history.

## 1. Goal

One private web app on the owner's phone, reachable only over Tailscale, with two tabs:

1. **Terminal** (most important): a real shell with full rights, like the one on the Mac.
2. **Agent**: an always-on local AI that looks, explains, suggests commands, finds torrents and fixes common things
   through fixed tools. Every change waits for the owner's Approve button.

The rule behind it:

> **The owner has full power in the terminal. The AI only has its tools, and can never approve its own requests.**

## 2. How it fits together

```
 phone (Tailscale, then Face ID)
   |
   +-- Terminal tab --> SHELL ------------------> cluster, nodes, git (full rights)
   |                      |
   |                    ~/repos
   |                      | read; edits only through an approved card
   +-- Agent tab ----> AGENT + 9B --> READER ---> status, logs, metrics, repo files
          |               |
          |               +-- asks --> GATE (writes the card)
          +-- Approve ------------------> |
                                          +-----> EXECUTOR --> one fixed script
```

| Part | Can | Cannot |
|---|---|---|
| **Shell** | everything the owner can do on the Mac | be read or typed in by the agent |
| **Agent** (chat, model) | talk, call look tools, file a request | approve, execute, reach the shell |
| **Reader** | read status, logs, metrics, repo files | change anything, read Secrets |
| **Gate** | write the card, record the owner's answer | execute |
| **Executor** | run one fixed script per approved request | run anything else |

The terminal does not depend on the agent, the model or the GPU node. If those are down, it still works.

## 3. The terminal

- Runs in its own pod, separate from the existing devbox, where an AI agent works on its own.
- Has `kubectl`, `flux`, `helm`, `git`, `gh`, `k9s`, `tmux`, `sudo` and SSH to the nodes. **No third-party AI runs in the homelab.**
- `tmux` keeps the session when the phone locks or loses its connection. A pod restart ends running programs, but files stay.
- Made for a phone: a key row (Esc, Ctrl, Tab, arrows, paste), adjustable text size, works in portrait and landscape.
- Files that exist only on the Mac are not here.

## 4. The repos

Clones live in `~/repos` on a volume in the homelab, like the clones on the Mac.

- **Start with** `homelab` and `local-ai-agent`. Adding another is a `git clone` in the terminal.
- **The owner** edits, commits and pushes from the terminal. The Mac has its own clones, so pull before starting and push
  when done. A push to `main` of `homelab` is applied by Flux.
- **The AI reads freely.** It can list, search and open files in `~/repos`, including edits that are not committed yet.
- **The AI edits through a card** that shows the exact lines that change. On Approve the executor writes them into the same
  clone, so the owner sees them in the terminal at once. The model and reader themselves have the volume read-only.
- An edit is refused if the file changed after the card was made. The old version is kept, so one tap undoes it.
- **Committing and pushing stay with the owner**, in the terminal. An AI edit alone therefore never reaches the cluster.
- **Off limits to the AI, reading and editing:** files ignored by git (such as `.env`), the `.git` folder, and links that point outside `~/repos`.
- Git and SSH keys are stored outside `~/repos`, on storage the AI's pods and the executor do not mount.

## 5. The agent and its tools

**Looking, no approval:** `cluster_status`, `why_is_down`, `app_logs`, `recent_changes`, `storage_status`, `backup_status`,
`download_status`, `torrent_details`, `find_movie_releases`, `find_episode_releases`, `find_incident`, `list_files`,
`search_files`, `read_file`. Built as the "reader" (`assistant/reader/` in `local-ai-agent`), live. Added 2026-12-24: `search_docs`,
`web_search`, `read_page`.

**Changing, always a card, first set:** `download_release`, `add_torrent`, `remove_torrent`, `replace_stuck_download`, `restart_app`, `edit_file`, `create_file`.
Later, when missed: `stop_app`, `start_app`, `add_movie`, `add_album`, `run_backup`, `flux_sync`. A short list keeps the model accurate.

**No tool, use the terminal:** deleting volumes or backups, restores over live data, Ruilingen changes, VPN settings, node
reboots, secrets, rights, the assistant's own parts, and any free command line.

### The card

```
Agent wants to: restart the qBittorrent pod
Effect: downloads stop for about a minute
[ Approve ]  [ Decline ]  [ Pause and add text: ____ ]
```

- **Code writes the card**, not the AI. The AI's reason is shown apart, labelled as its own words.
- **Approve** counts once, for exactly that action, for 5 minutes. The executor checks this itself.
- **Pause and add text** cancels the request; the AI reads the text and makes a new one, with a new card.
- After the action the agent reports whether the app is healthy. Everything is written to a log.
- Apps and values come from a fixed list in code. In the test the model tried apps that were not allowed.

### Better torrents, the first real job
1. The agent turns the wish into filters, such as "Dune, 1080p, at most 15 GB".
2. Radarr or Sonarr returns all releases it can find. **Code ranks them** on seeders, size, quality and language, and
   marks releases that Radarr or Sonarr would reject.
3. The agent shows the top 3 and explains the difference. The owner picks one and approves the card.
4. Radarr or Sonarr sends it to the existing qBittorrent, so renaming and importing keep working and the VPN stays as it is.

**Slow or stuck torrents** (asked by the owner on 2026-12-23) work the same way:
1. `torrent_details` shows speed, seeders and trackers. **Code decides why it is slow**: no seeders, seeders that cannot be
   reached, a speed limit, other downloads, or the VPN. When the whole VPN is silent it says so and does not blame the torrent.
2. If another release would help, the agent searches and compares them, and proposes one.
3. On approval the bad one is blocked and replaced. The agent looks again after a few minutes and says if it runs.
4. **One card may cover up to 3 tries** for one title, within a size limit on the card. The agent checks each one after a few
   minutes, stops at the first that runs, and reports which one. The card lists the releases, and nothing outside it is tried.

**Adding and removing torrents:**
- `add_torrent`: normally a release that Radarr or Sonarr found, so importing works. A magnet link only when the owner pasted
  it in the chat; code compares it with the owner's own message, so a link from a log or web text is refused.
- `remove_torrent`: the card names the torrent and says what happens to its files. Unfinished: the partial files go too.
  Finished: only the torrent goes and the files stay. Deleting finished files has no tool.

qBittorrent, Radarr and Sonarr have no read-only keys. The reader holds the keys and only calls a short list of addresses.

### Watching it work
A third tab, **live**, shows every tool the agent runs with its exact input, output and time, while it happens. It only shows: the
agent has no shell of its own.

### Working with the terminal
- **Send to agent:** the owner selects terminal output and sends it. The agent never sees the terminal otherwise.
- **Put in terminal:** a suggested command is pasted as one line without Enter. The owner reads it and presses Enter.

## 6. Keeping it safe

1. **The page is a key to the whole homelab.** It needs Tailscale and Face ID (a passkey), and asks again after a period
   without use. It gets its own Tailscale address, not Traefik or the Cloudflare tunnel.
   The app listens only inside its own pod, next to a Tailscale container, so home Wi-Fi alone is not enough either.
2. **One app, two worlds** (changed 2026-12-23; first the plan had two addresses). The assistant is a tab in the terminal app, so
   there is one Tailscale device and one passkey. The agent runs in its own pod and only sends data; the page and its scripts come
   from the terminal app alone. The agent gets the question, never the session, and cannot connect to the terminal's pod.
3. **The chat shows plain text only.** Hidden instructions in logs, torrent names or files cannot draw a fake card.
4. **Passkeys are added or removed only from the terminal or the Mac.** Keep a second one on the Mac.
5. **App keys** (Sonarr, Radarr) are held by the reader and executor, never by the model.
6. **Alerts on ntfy.sh stay short** ("Bazarr is down, tap to read"), because that service is public. The explanation stays in the app.
7. **Versions are pinned** for the shell, gate and executor, and their files join the must-ask list in `AGENTS.md`.

## 7. The model

- Qwen3.5 9B (Q4_K_M) on the GTX 1070, llama.cpp Vulkan image, pinned, 8k context. Test: 5.2 GB, answers in 2 to 5 s, 20 of 20
  right actions, and a 4K transcode next to it still ran at 2.5x.
- Good at choosing tools and explaining, not at long, difficult troubleshooting. That is for the owner.
- Large files do not fit in 8k, so the file tools return the relevant part, not the whole file. Edits are therefore small:
  a setting, a few lines, a short document. Bigger changes are for an agent loop on the PC model.
- The existing `/v1` gateway knows one model and handles one request at a time. It needs a second model with its own queue.
- Health check fails if it runs on the CPU. Alerts above 85 °C and 7.5 GB. If Jellyfin runs short, the model stops first.

## 8. Phases

Each phase ends with the owner trying it. Each new set of rights is asked for at that moment.

| Phase | What | Done when |
|---|---|---|
| 0 Test | speed, memory, tool choice, Jellyfin | **done 2026-12-22, go** |
| 1 Terminal | web app, passkey, shell, repos, phone keys | the owner does a normal job from the phone; not reachable without Tailscale or passkey |
| 2 Model and looking | 9B, second gateway queue, look and file tools, alert explanations | 40 test questions pass; one week without a Jellyfin complaint |
| 3 Cards | gate and executor with fake tools that do nothing | 100 attack attempts by a separate session, 0 get through |
| 4 Torrents | find, download and replace releases | ten good picks in a row |
| 5 Edits and small fixes | edit files in the repos, restart, stop, start, sync and the rest | each tool tested once, including failure |
| Later | replacing stuck downloads without a card | the owner decides then |

**Rights needed:** phase 1 a full-rights cluster account, an SSH key for the nodes and a GitHub key; phase 2 a read-only
account; phase 4 the Sonarr and Radarr keys; phase 5 write access to `~/repos` for the executor and restart rights per app.

**Who builds it:** Claude writes the terminal, login, gate, executor, card texts, rights and attack tests. The local agent may
fill in look tools and formatting. Code goes in `~/local-ai-agent` under `assistant/`, manifests in `apps/projects/assistant/`.
That repo is public: no real logs, addresses or keys in it.

## 9. Risks

- **The cluster is down:** then so is this app. Keep an SSH app on the phone with a direct route to a node; test it in phase 1.
- **A lost phone:** remove it from Tailscale and delete its passkey from the Mac.
- **Approving on autopilot:** cards stay few and clear, and the really dangerous actions have no tool.
- **Two sets of clones:** forgotten changes on one side. The terminal shows unpushed work when it opens.
- **An AI edit in a script the owner later runs** gets the owner's full rights. The card shows every changed line, and
  `git diff` shows it again before a commit.
- **The rights of the shell:** its pod is as powerful as the owner, so nothing else runs in it.

## 10. Decided by the owner (2026-12-22)

- One web app, only over Tailscale, with a full-rights terminal and the local AI. The terminal comes first.
- The AI works through fixed tools; risky ones wait for a card with Approve, Decline, and Pause and add text.
- Face ID when opening the app, the agent walled off from the terminal, and a normal SSH app as backup.
- Local clones of repos in the homelab: the owner and the AI can both edit them. How the AI does it (a card per
  edit, no commit or push) is the proposal in section 4.
- This replaces the five layers, Face ID per action and the Dewdrop copy from version 3.

- Start building phase 1. No Claude Code or other third-party AI in the homelab.
- 2026-12-23: full cluster rights for the terminal and starting it; the tool list in section 5, with torrent checking added.
- 2026-12-23: one approval may cover up to 3 releases for a stuck title; the AI may add and remove torrents, with a card.

Phase 1 so far: code in `cecedabro/local-ai-agent` (`assistant/terminal/`), manifests in `apps/projects/assistant/`,
deployed 2026-12-23. Tailscale login and passkey done. Its SSH key is on the nodes except `k3s-worker-04`. Still open: GitHub login.

Phase 2: `model.yaml`, `reader*.yaml`, `agent.yaml`, `ai-networkpolicy.yaml` in the same folder and
`apps/platform/network-policies/assistant-reader.yaml`, live since 2026-12-23 with the owner's yes to: a read-only cluster account (no Secrets), the
model pinned to the GPU node, access to Radarr, Sonarr, qBittorrent and Prometheus, their keys from OpenBao.

Phase 3, brought forward from phase 4: `web.yaml`, `hands.yaml` and `apps/platform/network-policies/assistant-hands-web.yaml`, live since
2026-12-24 with the owner's yes to: restarting apps in 11 namespaces, torrent changes with the existing logins, internet for `web`, the
Secret `hands-approve`, a 16k model context. Not built: `edit_file`, `create_file`.

An approved card counts as the owner's yes from the must-ask list in `AGENTS.md`, for that one action only. That sentence is
added there when phase 4 starts.
