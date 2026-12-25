# Atlas live: plan (draft)

Status (2026-12-25): **draft, nothing built**. Asked for by Cédric. The monitoring session continues it with him and owns
the atlas from now on (`scripts/atlas/`, `apps/platform/atlas/`). Steps marked **ASK** need his yes at that moment.

## Goal

The atlas becomes the one dashboard of the homelab: what runs, how it is doing and what flows where, live, with real
numbers, in 2D and 3D. It stays behind Face ID, on the home network and Tailscale only. Someone who breaks into the atlas
must not get into the cluster through it.

## 1. One-way data

```
apps, nodes --> Prometheus <--asks-- collector --pushes--> atlas <-- your browser (Face ID)
                                     (nobody can            (cannot open a
                                      connect to it)         connection to anything)
```

| Part | May | May not |
|---|---|---|
| `atlas-collector` (new, own namespace) | ask Prometheus a fixed list of questions; push the answers to the atlas | be reached by anyone; read Secrets; use the Kubernetes API; reach the internet |
| `atlas` (exists) | receive data from the collector; show it after login | start any connection, as today |

Rules:

- **The collector pushes, the atlas never asks.** So there is no address or key in the atlas that leads further inside.
- The collector ignores everything in the atlas's reply except "received" or "not received".
- **No cluster account in the first version.** Prometheus already has the state of nodes, pods, restarts, volumes, backups and
  certificates (kube-state-metrics, Longhorn, Flux). An account for the Kubernetes API is only needed for faster news.
- The push address is not on the public or home route: only the collector can reach it (network policy), and it needs a key.
- The atlas checks every message: known fields, numbers in range, a maximum size. Text is always shown as text, never as
  page code, because an app can choose its own names.
- Look only: no restart, delete or silence buttons. Links to Grafana, Longhorn and Portainer do that, with their own login.

What this does not solve: whoever controls the atlas can still read what it shows, show false data, and see a password typed
into it. That password is now the same as for Prometheus and Longhorn. **Give the atlas its own password first (ASK: new
OpenBao path).**

The price of one-way: the page can only show what was sent. Free searching, such as through logs, stays in Grafana.

## 2. What is live, and how live

| Data | Source | Today | Delay |
|---|---|---|---|
| Nodes, disks, temperatures, GPU | Prometheus | there | 30 to 60 s |
| Pods, restarts, alerts, backups, volumes | Prometheus | there | 30 to 60 s |
| Traffic per pod, in and out | Prometheus (cadvisor) | there | 30 to 60 s |
| Requests, errors and speed per website | Prometheus (Traefik) | there | 30 to 60 s |
| **Who talks to whom, and how much** | nothing | **missing** | |
| Traffic through the Cloudflare tunnel | cloudflared's own numbers | not collected | |
| App events: film starts, download done, AI tokens per second | partly in Prometheus | to sort out | |

Moving dots on a line show the last measured speed. The page says how old each number is, and turns grey when the collector
is silent, so old data never looks live.

### The missing piece: who talks to whom

Prometheus knows that a pod sends 5 MB/s, not to which app. Options:

| Option | Gives | Costs |
|---|---|---|
| A. Estimate it from the map and the totals per pod | works at once | wrong when an app has several connections; must be labelled "estimate" |
| B. An eBPF agent on every node, for example coroot-node-agent | real connections between pods, as Prometheus numbers | runs with full rights on every node (**ASK**) |
| C. Replace the cluster network with Cilium and Hubble | the best picture | replaces the network of a running cluster; not worth it |

Advice: start with A, then try B on one node for a few days and measure its use. Check first how well B is maintained, which
rights it really needs, and what it records. It must not record the content of traffic.

### Real data, but not private data

Shown: amounts, speeds, counts, states, app and node names. **Never shown or sent:** chats, search terms, file contents,
addresses of visitors, anything from inside Ruilingen (only up, down and its traffic), secrets. To decide: film and series
titles (section 6).

## 3. Views

| View | What you see |
|---|---|
| **Home** (opens first, phone) | one line: all well, or what is wrong; alerts, backups, disks, internet |
| **Flow** | the present map, with moving traffic; thickness and speed are the real amounts |
| **Space (3D)** | namespaces as clusters of glowing apps, traffic as streams between them; fly to one and open it |
| **Machines (3D)** | the six nodes and the NAS as towers, pods as blocks: size is memory, brightness is CPU |
| **Time travel** | drag a slider through the last 24 hours and watch an outage happen again |
| **What if** | switch off a node and see what falls; exists in 2D, comes to 3D |
| **Lineage and gaps** | every fact with its source, as now |

Look: dark, calm when all is well; colour and movement mean something, they are not decoration. Status is never colour alone.
2D stays the default on the phone and is always one tap away.

Technique: Three.js, shipped with the atlas, nothing loaded from other sites. WebGL first: there are reports of trouble with
the newer WebGPU on iOS 26. Budget to test on his iPhone: smooth at 60 frames, 30 in low-power mode, still picture with
"reduce motion", nothing drawn while the page is hidden.

## 4. The map itself

The map (parts, connections, sources) stays a snapshot, made by `scripts/atlas/update.sh`. Live data is laid on top by
component id. Something that is live but not on the map shows up as "new, not on the map yet"; that is also the sign to
update. Building the map inside the cluster is not advised: it opens programs inside pods, which is far too much right for a
service that always runs.

Lineage gaps to close (snapshot of 2026-12-25):

- 10 parts without a known connection: 7 secrets, 2 services, 1 storage class. Give each a connection or a written reason.
- 29 pods where the script cannot see open connections. Option B above would solve most.
- The login copies `dashboard-login` count as "unused": check if that is true or a gap in the script.

## 5. Phases

| # | What | Done when | Needs |
|---|---|---|---|
| 0 | Mockups of Home, Flow and Space with made-up numbers | he picks a direction | his taste |
| 1 | Own password for the atlas; its own image instead of Dewdrop's | login works, old password refused | **ASK** |
| 2 | Collector and push, Home view | a stopped test pod shows within 60 s; from inside the atlas pod every connection out fails | **ASK** (new service, policy on Prometheus) |
| 3 | Live Flow view, with estimates labelled; tunnel numbers | totals match Grafana | |
| 4 | Space and Machines in 3D | smooth on his iPhone | |
| 5 | Real connections (eBPF), one node first | use measured, he agrees to the rest | **ASK** |
| 6 | Time travel and app events | an earlier outage can be replayed | |

Each phase is usable by itself. Test for every phase: try to get out of the atlas pod to the API, Prometheus, a LAN address and
the internet. All must fail.

## 6. To decide with Cédric

1. Show film and series titles, or only "1 film is playing"?
2. Only him, or a simpler view for housemates later? Advice: only him.
3. How much history for time travel: 24 hours or 7 days?
4. Is one fixed look right, or a choice of themes?
5. Is a delay of 30 to 60 seconds good enough? Faster means more load on Prometheus.

## 7. Risks

- **Wrong but pretty:** an estimate that looks measured. Hence labels and the age of the data.
- **Load:** six nodes with little memory. Measure the collector and the agent; Prometheus has about 270,000 series now.
- **Size:** 3D can eat all the time. Home and the safe data path come first.
- **Two sessions, one file:** the monitoring session edits the atlas and the Prometheus values; main infrastructure fixes what
  the atlas finds.
