# Open follow-ups and long-lived facts (updated 2026-12-24)

So a fresh checkout has them. Keep this short and true; remove a line when it is done. No secrets here.

## Needs a decision from the owner
- **Prometheus is backed up although that was not the plan**: its volume is in the groups `metrics` and `default`. It costs space on the NAS
  and in B2. Either take it out of `default`, or accept it.
- **Old versions in B2** are kept for ever (214 GB on 2026-12-25). Dewdrop's were deleted on 2026-12-26; the nightly copy adds new old versions, encrypted ones. Proposed: a bucket rule
  that deletes old versions after 30 days. Can't be undone, and means a deleted backup can be fetched for 30 days only.
- **Ruilingen's old SQLite volume** `ruilingen-data`: planned to delete about 2027-01-03.
- **Heartbeat from outside**: the `Watchdog` alert needs a healthchecks.io address, so that someone notices when everything is down.
- **Renovate**: dashboard works since 2026-12-24; check that PRs come on Saturday 2026-12-26 ([incident](incidents/2026-12-24-renovate-never-ran.md)).

## Open projects
- **MetalLB on gpu-01**: its two pods there (`metallb-speaker`, `metallb-frr-k8s`) have no toleration for the GPU taint and would not come back after a
  delete. Not urgent: the other five nodes can announce the addresses. Fix: a toleration, or accept five nodes.
- **HA control plane**: needs 3 etcd servers (2 is worse than 1); convert cp-01 from SQLite to embedded etcd first.
  Rehearsed 2026-12-24. New RAM done 2027-01-02. Idea of Cédric (2027-01-02): `k3s-worker-03` and `k3s-worker-04` as the two extra servers, later, once
  the nodes have proven stable. Then worker-05 is not technically needed. To fix in the plan first:
  - nine NetworkPolicies allow the API only at `192.168.50.10:6443` (assistant, cert-manager, external-secrets, monitoring, openbao, portainer):
    add `.14` and `.22` before a second server joins;
  - etcd snapshots on each server's own disk first, then a copy to the NAS (the NAS hangs on cp-01);
  - a second CoreDNS pod on another node; `--disable servicelb` on the new servers; no taint on 03 and 04;
  - repeat the disk test under Longhorn load, also on cp-01; check host firewalls and whether 03 and 04 are on Tailscale.
  Plan: [architecture/cluster.md](architecture/cluster.md). Owner's yes needed (control-plane count, datastore).
- **NAS**: LVM linear over 4 x 1 TB, no redundancy, data mostly on the first drive, and the USB caddy runs at USB 2.0 speed. Advice so far: two larger
  CMR drives as a mirror, on USB 3. Backups are off-site in B2, media is not.
- **Bad sectors** on the SSD of `k3s-worker-01`: watch the alert `DiskSectorsGrowing`.
- **HvA portfolio database** has no volume. The site fills it at its own start, so nothing unique is lost, but when only the database restarts the page
  breaks until `portfolio-web` restarts too. Both have no memory limit, on purpose until this is solved (made by hand, not in Flux).
- **Hand-made secrets** not yet in OpenBao: list in [architecture/secrets.md](architecture/secrets.md). Moving them is a possible cleanup (owner
  creates the paths).
- **qBittorrent** sometimes stops moving data for new torrents, cause unknown ([incident](incidents/2026-12-09-qbittorrent-no-traffic.md)). An alert on
  low traffic is proposed.
- **Minecraft networking**: outside play repaired 2027-01-02, a join from outside is still to be tested; survival 2 needs router forwards, and a changed
  public address must be set by hand ([incident](incidents/2027-01-02-minecraft-no-players-from-outside.md)). Survival and creative are outside Flux and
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
