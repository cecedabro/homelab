# Open follow-ups and long-lived facts (mirrored from the Claude memory notes, 2026-12-21)

So a fresh checkout has them. Keep this short and true; remove a line when it is done. No secrets here.

## Open projects
- **HA control plane**: needs 3 etcd servers (2 is worse than 1); convert cp-01 from SQLite to embedded etcd first.
  Plan: [architecture/cluster.md](architecture/cluster.md). Owner's yes needed (control-plane count, datastore).
- **NAS redundancy**: LVM linear over 4 x 1 TB, no redundancy, data mostly on the first drive. RAID 5/10 is a future
  project; backups are off-site in B2, media is not.
- **Minecraft networking**: NetherNet works over the LAN and through the Pi relay; the Helm releases are outside Flux and
  their probes are hand-patched, so never `helm upgrade` them blindly ([apps/projects/minecraft/README.md](../apps/projects/minecraft/README.md)).
  A plain Deployment instead of the itzg chart would make probes configurable.
- **Flux `prune`**: still `false` ([decisions/0004-flux-prune-false.md](decisions/0004-flux-prune-false.md)); switching is the owner's call.
- **Hand-made secrets** not yet in OpenBao: woodshed and agent-status Secrets, `open-webui-secret`, Flux write deploy key.
  Moving them into OpenBao plus ExternalSecrets is a possible cleanup (owner creates the paths).
- **k3s upgrades** are gated by the node label `homelab/k3s-upgrade=allowed`; they need the owner present (OpenBao may reseal).
- **Ruilingen**: old SQLite PVC `ruilingen-data` kept until the owner agrees to delete it (planned about 2027-01-03).
- **Music stack** (Lidarr, Navidrome): plan and status in [music-stack-plan.md](music-stack-plan.md).
- **Monitoring**: [monitoring-plan.md](monitoring-plan.md).

## Local AI agent (cluster side in `apps/projects/ai-agent/`, repo `cecedabro/local-ai-agent`)
- The model runs on the owner's Windows PC (WSL2, llama-server, alias `coder`); the devbox pod only reaches it over the LAN/Tailscale.
- Bump the devbox image tag by hand only, or let the idle-update automation do it: a restart kills a running agent loop.
- Open WebUI can use llama-server as an OpenAI-compatible connection instead of Ollama.
- Setup details: [apps/projects/ai-agent/README.md](../apps/projects/ai-agent/README.md).

## Personal side projects (not cluster apps)
- Recipe device (Raspberry Pi 5 on the fridge): personal use only, design agreed 2026-12-20, nothing built in this repo.

## Where memory notes still live
The Claude memory folder on the owner's Mac is only a pointer list; if it differs from this file, this file wins.
