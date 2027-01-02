# Homelab architecture

How the cluster is put together and how the pieces depend on each other.
For day-to-day tasks see [runbooks/](runbooks/README.md); for the history of changes (and how to
undo them) see [changes/](changes/README.md).

## The big picture

```
                    Internet
                       │
        ┌──────────────┴───────────────┐
        │ Cloudflare                   │   public:  jellyfin.cedricschippers.dev
        │  - Tunnel (k3s-homelab)      │            cedricschippers.dev
        │  - DNS                       │            hva-portfolio, scopeo, dewdrop, scrum
        │                              │            ruilingen.app, test.ruilingen.app
        └──────────────┬───────────────┘   (outbound tunnel, no open ports at home)
                       │ cloudflared x2 (namespace cloudflare)
 Home LAN 192.168.50.0/24 ── ASUS RT-AX82U ── 8-port gigabit switch
   │
   ├─ k3s-cp-01      .10  Dell Latitude 3420   control plane + SQLite datastore + NFS server + Longhorn
   │                       └─ USB 4-bay drive caddy, ext4, /mnt/media-storage (3.6 TB)
   ├─ k3s-worker-01  .11  HP EliteDesk 800 G2  general workloads + Longhorn
   ├─ k3s-worker-02  .12  HP EliteDesk 800 G2  general workloads + Longhorn
   ├─ k3s-gpu-01     .13  HP Z400 + GTX 1070   Jellyfin, assistant model (taint dedicated=gpu) + Longhorn
   ├─ k3s-worker-03  .14  HP EliteDesk 800 G2  general workloads + Longhorn (joined 2026-12-20)
   └─ k3s-worker-04  .22  HP EliteDesk 800 G2  general workloads + Longhorn (joined 2026-12-20)

 Internal names:  https://<app>.home.cedricschippers.dev  ──►  Traefik 192.168.50.100
 Remote (you):    Tailscale on the nodes (subnet routing); homelab terminal (its own Tailscale device)
 Minecraft:       phone ─► mom's Ziggo modem ─► Pi 2 relay ─(Tailscale, through cp-01)─► .104 / .113 / .115  (see apps/projects/minecraft)
```

All nodes run Ubuntu 24.04 and k3s v1.35. `k3s-gpu-01` is tainted `dedicated=gpu`: only pods that tolerate it
(Jellyfin, the assistant's model, the GPU exporter) schedule there. `k3s-cp-01` has the control-plane taint. The old `k3s-uwv-01/02` nodes no longer exist.

## Why it is built this way
- **Git decides** (Flux): every change is visible, can be undone, and most of a rebuild comes from this repo.
- **Nothing at home is open to the internet**: the tunnel dials out, and everything private needs the LAN or Tailscale.
- **Data survives a broken node** (three copies), **a mistake** (nightly backups) **and a lost house** (B2). Media files are the exception.
- **Secrets stay out of git**, because the repo is public.
- **One namespace per app, closed by default**, so one app's problem stays there.

The choices with their downsides: [decisions/](decisions/README.md).

## Layers (one file each)
| Layer | File |
|---|---|
| 1. Cluster: k3s, HA plan, known weak spots | [architecture/cluster.md](architecture/cluster.md) |
| 2. Networking (MetalLB, Traefik, certificates, Cloudflare, Tailscale, NetworkPolicies) | [architecture/network.md](architecture/network.md) |
| 3. Storage (Longhorn, NAS, local-path) | [architecture/storage.md](architecture/storage.md) |
| 4. Secrets (OpenBao, External Secrets) | [architecture/secrets.md](architecture/secrets.md) |
| 5. Apps and 6. How the media stack clicks together | [architecture/apps.md](architecture/apps.md) |
| 7. Self-maintenance and 8. Monitoring and alerting | [architecture/maintenance-and-monitoring.md](architecture/maintenance-and-monitoring.md) |
| 9. GitOps: Flux and Renovate | [architecture/gitops.md](architecture/gitops.md) |

Old section names, kept so old links still land here: "1. Cluster: k3s", "2. Networking", "3. Storage", "4. Secrets",
"5. Apps", "6. How the media stack clicks together", "7. Self-maintenance (scheduled)", "8. Monitoring and alerting",
"9. GitOps: Flux and Renovate", "Known weak spots and the plan for them", "HA control plane (plan, not done)" (all in the files above).
