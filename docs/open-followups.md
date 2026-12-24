# Open follow-ups and long-lived facts (updated 2026-12-24)

So a fresh checkout has them. Keep this short and true; remove a line when it is done. No secrets here.

## Needs a decision from the owner
- **Longhorn on cp-01 and gpu-01** would not come back after an upgrade: add tolerations in a planned maintenance moment (all apps with a volume stop,
  Ruilingen too; the taints stay as they are, decided 2026-12-24), and do not upgrade Longhorn until then
  ([incident](incidents/2026-12-24-longhorn-pods-on-tainted-nodes.md)).
- **Ruilingen's hourly dumps**: setting changed on 2026-12-24; check that the first nightly backup is there ([incident](incidents/2026-12-24-ruilingen-dumps-not-in-nightly-backup.md)).
- **Prometheus is backed up although that was not the plan**: its volume is in the groups `metrics` and `default`. It costs space on the NAS
  and in B2. Either take it out of `default`, or accept it.
- **`media/media-shared`** (100 Gi) seems unused. Deleting it frees reserved space on three nodes.
- **Ruilingen's old SQLite volume** `ruilingen-data`: planned to delete about 2027-01-03.
- **Heartbeat from outside**: the `Watchdog` alert needs a healthchecks.io address, so that someone notices when everything is down.
- **Renovate**: dashboard works since 2026-12-24; check that PRs come on Saturday 2026-12-26 ([incident](incidents/2026-12-24-renovate-never-ran.md)).

## Open projects
- **HA control plane**: needs 3 etcd servers (2 is worse than 1); convert cp-01 from SQLite to embedded etcd first.
  Plan: [architecture/cluster.md](architecture/cluster.md). Owner's yes needed (control-plane count, datastore).
- **NAS**: LVM linear over 4 x 1 TB, no redundancy, data mostly on the first drive, and the USB caddy runs at USB 2.0 speed. Advice so far: two larger
  CMR drives as a mirror, on USB 3. Backups are off-site in B2, media is not.
- **Bad sectors** on the SSD of `k3s-worker-01`: watch the alert `DiskSectorsGrowing`.
- **`k3s-worker-04` login**: no SSH key on it yet; bring it in line with the other nodes (keys only, sudo with a password).
- **NetworkPolicies without worker-03/04**: agent-status, dewdrop, scopeo, scrum-agent, searxng, weatherstation and woodshed keep their own node list, still
  with only the older nodes. The apps work now, also on the new nodes; add `10.42.3.0/32`, `.3.1/32`, `.6.0/32` and `.6.1/32` to be safe.
- **Hand-made secrets** not yet in OpenBao: list in [architecture/secrets.md](architecture/secrets.md). Moving them is a possible cleanup (owner
  creates the paths).
- **qBittorrent** sometimes stops moving data for new torrents, cause unknown ([incident](incidents/2026-12-09-qbittorrent-no-traffic.md)). An alert on
  low traffic is proposed.
- **Minecraft networking**: NetherNet works over the LAN and through the Pi relay; survival and creative are outside Flux and
  their probes are hand-patched, so never `helm upgrade` them blindly ([README](../apps/projects/minecraft/README.md)).
  Survival 2 shows the way out: a plain Deployment with the probes in git.
- **Flux `prune`**: still `false` ([decisions/0004-flux-prune-false.md](decisions/0004-flux-prune-false.md)); switching is the owner's call.
- **k3s upgrades** are gated by the node label `homelab/k3s-upgrade=allowed`; they need the owner present (OpenBao may reseal).
- **Assistant**: next phases in [assistant-plan.md](assistant-plan.md). **Music**: Soulseek, [music-stack-plan.md](music-stack-plan.md).
  **Monitoring**: small open points in [monitoring-plan.md](monitoring-plan.md).

## Local AI agent (cluster side in `apps/projects/ai-agent/`, repo `cecedabro/local-ai-agent`)
- The model runs on the owner's Windows PC (WSL2, llama-server, alias `coder`); the devbox pod only reaches it over the LAN/Tailscale.
- New devbox images start by themselves when the agent is idle; do not restart the pod by hand during a loop, that ends it.
- Open WebUI can use llama-server as an OpenAI-compatible connection instead of Ollama.
- Setup details: [apps/projects/ai-agent/README.md](../apps/projects/ai-agent/README.md).

## Personal side projects (not cluster apps)
- Recipe device (Raspberry Pi 5 on the fridge): personal use only, design agreed 2026-12-20, nothing built in this repo.

## Where memory notes still live
The Claude memory folder on the owner's Mac is only a pointer list; if it differs from this file, this file wins.
