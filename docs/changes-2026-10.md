# Changes of 12–13 October 2026 (and how to undo them)

A hardening and clean-up pass over the whole cluster. Each entry: what changed, where, and how
to revert. Commits are on `main`; `git log --oneline` shows them in order. "Live only" means the
change was made in the cluster and is not (fully) expressed in this repo.

## Cluster and nodes
| Change | Where | Undo |
|---|---|---|
| k3s ServiceLB disabled (MetalLB does all LoadBalancer IPs) | on k3s-cp-01: `/etc/rancher/k3s/config.yaml` = `disable: [servicelb]` | remove the file/line, `sudo systemctl restart k3s` |
| multipathd blacklist for Longhorn devices on worker-02 (fixed "mount point busy") | on k3s-worker-02: `/etc/multipath.conf` | delete the `blacklist {}` block, restart multipathd (not recommended) |
| NAS uplink fixed: cp-01 moved to a gigabit port (was 100 Mbit/s) | hardware | – |
| Leftover `prometheus-operator` (default ns) + its 10 `monitoring.coreos.com` CRDs removed | live | reinstall from prometheus-operator bundle (nothing used it) |
| Descheduler (nightly rebalance, system namespaces + openbao excluded) | `apps/descheduler/values.yaml` | `helm -n kube-system uninstall descheduler` |
| Resource requests/limits on all app workloads | values/manifests per app | remove the `resources:` blocks, redeploy |
| Image pins: FlareSolverr v3.5.2, Minecraft, gluetun (by digest) | `apps/flaresolverr`, `apps/minecraft`, `apps/qbittorrent` | change back to `:latest` |

## Storage and backups
| Change | Where | Undo |
|---|---|---|
| Longhorn: pods move off a dead node; drain waits for replica eviction | live `settings.longhorn.io` (recorded in `apps/longhorn/values.yaml`) | `kubectl -n longhorn-system patch settings.longhorn.io node-down-pod-deletion-policy --type=merge -p '{"value":"do-nothing"}'` (and `node-drain-policy` → `block-if-contains-last-replica`) |
| Prometheus volume: old system snapshot removed + trimmed (20 GB → 10 GB) | live | – |
| Weekly fstrim job | `apps/longhorn/recurring-trim.yaml` | `kubectl delete -f` it |
| Prometheus volume in group `metrics` (no backups, still trimmed) | live label on the volume | `kubectl -n longhorn-system label volumes.longhorn.io pvc-5e0e47f7-10f3-4bc2-acb7-9f5dd72a26fa recurring-job-group.longhorn.io/metrics-` |
| Backup target `nfs://192.168.50.10:/mnt/media-storage/longhorn-backups` | live `backuptargets.longhorn.io/default` | set `spec.backupTargetURL` to `""` |
| NFS export of `longhorn-backups` to the pod network | on cp-01: `/etc/exports` (last line) + `exportfs -ra` | remove the line, `sudo exportfs -ra` |
| Daily Longhorn backup (02:00, keep 7) | `apps/longhorn/recurring-backup.yaml` | `kubectl delete -f` it |
| Encrypted nightly k3s datastore backup to `/mnt/media-storage/k3s-backups` | `apps/k3s-backup/cronjob.yaml`, secret `kube-system/k3s-backup-passphrase` (live only) | `kubectl delete -f` it; delete the secret |

## Networking and access
| Change | Where | Undo |
|---|---|---|
| IP conflicts fixed: Grafana → .112, Longhorn UI → .104 (later removed), Readarr pinned to .103 | values files | – |
| Homepage/Jellyfin/Prowlarr services declared as LoadBalancer in values (were hand-patched) | values files | – |
| Prometheus exposed on .113 (later removed again) | `apps/prometheus/values.yaml` | – |
| **cert-manager** + Let's Encrypt ClusterIssuers (DNS-01 on Cloudflare) | `apps/cert-manager/` (installed with `--no-hooks`) | `kubectl delete -f apps/cert-manager/clusterissuers.yaml`; `helm -n cert-manager uninstall cert-manager` |
| Wildcard cert `*.home.cedricschippers.dev` as Traefik default | `apps/traefik/home-certificate.yaml` | `kubectl delete -f` it |
| DNS records `*.home` and `home` → 192.168.50.100 (DNS only) | Cloudflare dashboard (live only) | delete both A records in Cloudflare |
| Ingresses for every UI + basic auth for Longhorn/Prometheus/Alertmanager | `apps/traefik/ingresses.yaml`; secrets `dashboard-basic-auth`/`dashboard-login` (live only) | `kubectl delete -f apps/traefik/ingresses.yaml` |
| Prometheus and Longhorn UI moved to ClusterIP (IPs .113/.104 freed) | `apps/prometheus/values.yaml`; Longhorn svc patched live (recorded in `apps/longhorn/values.yaml`) | set the type back to `LoadBalancer` with the `metallb.io/loadBalancerIPs` annotation |
| Nextcloud trusts the pod network as proxy, no fixed `overwriteprotocol` | `apps/nextcloud/values.yaml` | restore `'overwriteprotocol' => 'http'`, remove `trusted_proxies` |
| NetworkPolicies: portfolio DB, OpenBao, and ingress isolation per app namespace | `apps/hva/networkpolicy-portfolio-db.yaml`, `apps/openbao/networkpolicy.yaml`, `apps/network-policies/` | `kubectl delete -f` the file(s) |
| Cloudflare tunnel: Helm chart replaced by a plain Deployment; token rotated | `apps/cloudflare/`; old release uninstalled | (the old token is invalid, so no way back to it) |

## Secrets
| Change | Where | Undo |
|---|---|---|
| OpenBao (manual unseal) + External Secrets Operator | `apps/openbao/`, `apps/external-secrets/` | – (secrets would have to be recreated by hand) |
| 7 secrets moved to OpenBao (see architecture.md § Secrets) | `apps/*/externalsecret*.yaml` | delete the ExternalSecret with `--cascade=orphan`: the Secret stays as a normal Secret |
| Grafana admin password changed (was the placeholder) | OpenBao `monitoring/grafana` | – |
| Nextcloud admin password rotated (old one leaked via git history) | OpenBao `nextcloud/nextcloud-admin` v2 | – |
| Git history rewritten: old Nextcloud password and relay IP removed from all commits; force-pushed | GitHub `main` | backup mirror existed only in a temp folder (gone); old clones must re-clone |

## Media stack
| Change | Undo |
|---|---|
| Radarr/Sonarr/Readarr run as UID 1000 (`podSecurityContext`) so imports hardlink instead of copy | remove `podSecurityContext` from their values |
| 37 untracked downloads imported (moved) into `/media/movies`; subtitles and extras moved next to them; leftover junk, 2 duplicates, a fake `.exe` and Obsession's extra dub tracks deleted | – (deleted files are gone) |
| Radarr: "On the Silver Globe" added; 4 movies without files removed from the list | re-add in Radarr |
| Sonarr: broken S01E01 (6% download) deleted and unmonitored | re-monitor in Sonarr |
| Radarr/Sonarr: import extra files (`srt,ass,ssa,sub,idx`) on | Settings → Media Management |
| Radarr/Sonarr → Jellyfin connection (library scan after import) | Settings → Connect → delete "Jellyfin" |
| Jellyfin Movies library path `/media` → `/media/movies` (done in the Jellyfin UI) | Jellyfin → Libraries |

## Monitoring
| Change | Undo |
|---|---|
| Grafana: Prometheus datasource provisioned | remove `datasources:` from `apps/grafana/values.yaml` |
| Alertmanager → ntfy (Secret `monitoring/alertmanager-ntfy`, live only) | remove `alertmanager.config`/`extraSecretMounts` from `apps/prometheus/values.yaml` |
| 10 alert rules + Longhorn metrics scrape | remove `serverFiles:` / `extraScrapeConfigs:` from `apps/prometheus/values.yaml` |

## Minecraft (stopgap, still to be finished)
Bedrock 1.26.52 only supports the NetherNet transport. Live only: `transport=nethernet` in both
servers' `server.properties`, and both Deployments patched to TCP probes on 19132. A plain
`helm upgrade` reverts the probes. The network path (NodePort, Pi relay, Fritz!Box) still has to
be redesigned for TCP 19132 + a UDP range.

## GitOps (Flux + Renovate)
| Change | Where | Undo |
|---|---|---|
| Flux v2.9.5 installed, syncing `clusters/homelab` from GitHub | `clusters/homelab/` | see below |
| 45 plain manifests applied by Flux (`prune: false`) | `apps/kustomization.yaml` | remove the file from the list (object stays) |
| 14 Helm releases adopted as HelmReleases (no restarts) | `apps/flux/` | see below |
| Renovate config | `renovate.json` (+ the Renovate GitHub App, installed by hand) | delete the file / uninstall the app |

**Removing Flux without losing apps**: HelmReleases and Kustomizations have finalizers; deleting
Flux's CRDs while they exist makes helm-controller *uninstall* the releases. So first:
```bash
kubectl -n flux-system patch kustomization apps flux-system --type merge -p '{"spec":{"suspend":true}}'
for r in $(kubectl -n flux-system get helmrelease -o name); do kubectl -n flux-system patch $r --type merge -p '{"spec":{"suspend":true}}'; kubectl -n flux-system patch $r --type json -p '[{"op":"remove","path":"/metadata/finalizers"}]'; done
for k in apps flux-system; do kubectl -n flux-system patch kustomization $k --type json -p '[{"op":"remove","path":"/metadata/finalizers"}]'; done
kubectl delete -f clusters/homelab/flux-system/gotk-components.yaml
```
The Helm releases, their pods and all manifests stay; you're back to `helm upgrade` by hand.

## Ruilingen (13 Oct)
| Change | Where | Undo |
|---|---|---|
| Ruilingen app: namespace, PVC, Deployment, ExternalSecret, NetworkPolicy | `apps/ruilingen/`, `apps/network-policies/ruilingen.yaml` | remove from `apps/kustomization.yaml` and delete the namespace (prune is off) |
| Flux image automation (follows `main-<timestamp>-<sha>` builds) | `apps/flux/image-automation.yaml` | remove it from `apps/kustomization.yaml`; delete the objects |
| Write deploy key "flux-image-automation (k3s homelab)" on GitHub + Secret `flux-system/homelab-git-write` | GitHub repo settings → Deploy keys; live Secret | delete the deploy key on GitHub and the Secret |

## 14 Oct: off-site backups, secrets, upgrades, Longhorn/MetalLB under Flux
| Change | Where | Undo |
|---|---|---|
| Off-site backup to Backblaze B2 (rclone crypt), nightly 05:00 | `apps/backup-offsite/` | remove from `apps/kustomization.yaml`, delete the CronJob |
| Alerts BackupJobFailed, OffsiteBackupStale | `apps/prometheus/values.yaml` | remove the two rules |
| ntfy URLs, dashboard login (ESO now generates a bcrypt htpasswd), k3s backup passphrase moved to OpenBao | `apps/prometheus/externalsecret-ntfy.yaml`, `apps/traefik/externalsecret-basic-auth-*.yaml`, `apps/k3s-backup/externalsecret.yaml` | delete the ExternalSecret with `--cascade=orphan` (the Secret stays) |
| system-upgrade-controller v0.20.2 + k3s Plans (opt-in per node label) + Renovate k3s manager | `apps/system-upgrade/`, `renovate.json` | remove from `apps/kustomization.yaml`, delete namespace `system-upgrade` |
| unattended-upgrades on every node (security updates, no auto reboot) | on the nodes | `sudo apt remove unattended-upgrades` |
| MetalLB and Longhorn adopted as Flux HelmReleases (no restarts), MetalLB pool in git | `apps/flux/helmreleases.yaml`, `apps/metallb/` | see "Removing Flux without losing apps" above |
| Jellyfin only mounts the NAS folders `movies` and `tv` (was: the whole NAS, incl. downloads and backups) | `apps/jellyfin/values.yaml` (`persistence.media.enabled: false` + `volumes`/`volumeMounts`) | restore `persistence.media` with `existingClaim: nfs-media`. Note: changing the type of the `media` volume needs the Deployment deleted once (`kubectl -n media delete deploy jellyfin`), Flux recreates it; a server-side merge can't change a volume's type |

## 15 Oct: Open WebUI
| Change | Where | Undo |
|---|---|---|
| Open WebUI (HelmRelease, namespace, PVC 5 Gi, LB 192.168.50.107, Ingress `chat.home.cedricschippers.dev`, NetworkPolicy) | `apps/open-webui/`, `apps/traefik/ingresses.yaml`, `apps/network-policies/open-webui.yaml`, `apps/flux/helmreleases.yaml` | remove from `apps/kustomization.yaml` + the HelmRelease; delete namespace `open-webui` (prune is off) |
| Secret `open-webui-secret` (random, live only) | namespace `open-webui` | `kubectl -n open-webui delete secret open-webui-secret` |
| Homepage tile (group AI) | `apps/homepage/values.yaml` | remove the tile |

## 15 Oct: Jellyfin as non-root
| Change | Where | Undo |
|---|---|---|
| Jellyfin runs as UID/GID 1000, capabilities dropped, fsGroup 1000 (was root) | `apps/jellyfin/values.yaml` (`podSecurityContext`, `securityContext`) | remove both blocks |
| All files/folders under `movies` and `tv` chowned to 1000:1000 (34 entries were `nobody`, 8 root; the arr apps run as 1000 and couldn't modify the `nobody` ones) | on the NAS, one-off | ownership only, nothing to undo |
Tested: writes in movies/tv/config/cache, NVENC encode and a full 4K HEVC GPU pipeline (decode, scale_cuda, h264_nvenc) as UID 1000.

## 19 Oct: Seerr
| Change | Where | Undo |
|---|---|---|
| Seerr (official OCI chart 3.10.0, app v3.5.0) in `media`, 1 Gi Longhorn volume, ingress `seerr.home.cedricschippers.dev`, Homepage tile | `apps/seerr/`, `apps/flux/*`, `apps/traefik/ingresses.yaml`, `apps/homepage/values.yaml` | remove the HelmRelease + values ConfigMap + ingress host + tile; `kubectl -n media delete pvc seerr-config` if the data should go too |
| Wizard in the browser (Jellyfin login, Radarr/Sonarr connections with their API keys) | live, stored in Seerr's own volume | re-run via Settings |

## 19 Oct: Minecraft NetherNet on the LAN (step A)
| Change | Where | Undo |
|---|---|---|
| Per-server MetalLB IPs (survival 192.168.50.104, creative .113) with TCP 19132 + UDP 32000-32019, externalTrafficPolicy Local | `apps/minecraft/service-nethernet.yaml` | remove from `apps/kustomization.yaml`, delete the two Services |
| `server-udp-ports=<LAN ip>:32000-32019:32000-32019` in each server's `/data/server.properties` (live, on the volume) | live only | delete the line and restart the server |
Verified: a real client connected and spawned on the survival server over the LAN (TCP handshake, then UDP port 32000). Internet access (Pi relay + Fritz!Box) is still the old RakNet path and does not work.

## 19-26 Oct: Minecraft over the internet (step B), backup limit
| Change | Where | Undo |
|---|---|---|
| NetherNet Services use `externalTrafficPolicy: Cluster` (with Local, kube-proxy on cp-01, the Tailscale subnet router, dropped packets the Pi forwarded to the LB IPs) | `apps/minecraft/service-nethernet.yaml` | set back to Local (breaks the Pi path) |
| Pi relay forwards the public ports over Tailscale: survival TCP 19132 + UDP 32000-32019 -> .104; creative TCP 19133 -> .113:19132 and UDP 32100-32119 -> .113:32000-32019 (iptables chains MC-PRE/MC-POST on the Pi) | `apps/minecraft/pi-forward.sh` (run by hand on the Pi) | `sudo iptables -t nat -F MC-PRE; sudo iptables -t nat -F MC-POST` |
| Fritz!Box port forwards to the Pi: TCP 19132, 19133; UDP 32000-32019, 32100-32119 | router UI | delete the four rules |
| Public address added as a second entry in `server-udp-ports` (live only, never in git) | each server's `/data/server.properties` | remove the entry, restart |
| Off-site backup `rclone --max-delete` 1000 -> 10000 (Longhorn's 7-day retention prunes ~2000 block files in one go; the first rotation failed the job on 21 Oct) | `apps/backup-offsite/cronjob.yaml` | set back to 1000 |

## 27 Oct: Bazarr (subtitles)
| Change | Where | Undo |
|---|---|---|
| Bazarr 1.6.2 in `media` (Deployment, 1 Gi Longhorn volume `bazarr-config`, ClusterIP), ingress `bazarr.home.cedricschippers.dev`, Homepage tile | `apps/bazarr/`, `apps/kustomization.yaml`, `apps/traefik/ingresses.yaml`, `apps/homepage/values.yaml` | see `apps/bazarr/README.md` |
| Setup in the browser: login, English language profile, OpenSubtitles account, Sonarr/Radarr connections | live, in Bazarr's volume | re-run via Settings |

## 31 Oct: Local AI agent (cluster side)
| Change | Where | Undo |
|---|---|---|
| Namespaces `ai-agent` (restricted) and `ai-waker` (privileged), devbox StatefulSet (replicas 0 until image + secrets exist; 30 Gi Longhorn, excluded from the nightly backup), NetworkPolicy, waker Deployment (replicas 0 until the PC's MAC is in OpenBao), ExternalSecrets from `secret/ai-agent/*` | `apps/ai-agent/`, `apps/kustomization.yaml` | see `apps/ai-agent/README.md` |
| New repo github.com/cecedabro/local-ai-agent (public since 31 Oct; the GHCR image package is still private until switched by hand) (PC scripts, devbox image, harness); its own `k8s/` folder moved here (OpenBao instead of SOPS, ntfy.sh instead of in-cluster ntfy, waker binds to the node's LAN IP) | GitHub | archive/delete the repo |
| Devbox points at the PC: `PC_HOST` 192.168.50.17, `PC_SSH_USER` cedric, `LLAMA_BASE_URL` http://192.168.50.17:8080/v1; NetworkPolicy allows 192.168.50.17 on 8080/2222 (router DHCP reservation for the PC still to do) | `apps/ai-agent/devbox.yaml` | empty the three values, remove the egress rule |

## 31 Oct: AI PC set up (remotely, over SSH from the Mac)
| Change | Where | Undo |
|---|---|---|
| OpenSSH server on Windows, key-only (`~/.ssh/pc-desktop` on the Mac), firewall Tailscale-only (100.64.0.0/10), PowerShell as shell | PC | `Stop-Service sshd; Set-Service sshd -StartupType Disabled`, or delete the key from `C:\ProgramData\ssh\administrators_authorized_keys` |
| Ollama uninstalled, models (7.5 GB) and `OLLAMA_HOST` removed. Open WebUI's Ollama URL (100.93.62.83:11434) is now dead | PC | `winget install Ollama.Ollama` |
| WSL Ubuntu moved to `F:\WSL\Ubuntu` (NVMe), `.wslconfig` 26 GB RAM / 8 GB swap, NAT; hostname `ai-pc` | PC | `wsl --manage Ubuntu --move <dir>`; `.wslconfig` |
| NVIDIA driver 560.94 -> 621.01 (display driver only, via pnputil) | PC | Device Manager -> roll back driver |
| CUDA 13.3 toolkit, llama.cpp v0.8.0 (sm_86), Qwen3.6-35B-A3B UD-Q4_K_XL, `llama-server` systemd unit (alias `coder`, API key in `/etc/llama/api-key`, N_CPU_MOE 26: ~36 tok/s), sshd on 2222 (no keys yet) | WSL | `systemctl disable --now llama-server ssh` |
| Boot task `ai-power` (S4U, elevated): keeps WSL up, portproxy 8080/2222 -> WSL; firewall rule `ai-wsl-in` (LAN only); hibernate off, sleep after 20 min; NIC wake on pattern off (magic packet only) | PC | `Unregister-ScheduledTask ai-power; netsh interface portproxy reset; Remove-NetFirewallRule -Name ai-wsl-in` |
| Longhorn `storageOverProvisioningPercentage` 100 -> 150: the 30 GiB devbox volume could not place a single replica (scheduling counts full volume sizes plus the 30% reserve; disks were ~25% used) | `apps/longhorn/values.yaml` | set back to 100 (new large volumes then fail to schedule) |
| Devbox and waker started (replicas 1); ExternalSecret templates trim values (pasted tokens had a trailing newline) | `apps/ai-agent/` | replicas 0 |
| Tailscale SSH policy: the default `autogroup:self` rule is `accept` instead of `check` (no browser login for `ssh agent@devbox`; the devbox is the only node running Tailscale SSH) | Tailscale admin, Access controls | set `"action": "check"` again |
| Devbox: Postgres 16 sidecar (localhost:5432, weather/weather/weather, test data only, emptyDir), `DATABASE_URL` in the ConfigMap, 512Mi memory-backed `/dev/shm` for Chromium. Memory limit stays 8Gi (worker-02 has 7.6 GiB). The existing NetworkPolicy already does default-deny + DNS + web/Tailscale + PC + waker (enforced by k3s' kube-router; no FQDN rules possible) | `apps/ai-agent/devbox.yaml` | remove the `postgres` container, the three volumes, the shm mount and `DATABASE_URL` |
| Devbox image 3c3e3d3 -> c9df160 (kustomize, shellcheck, psql, Chromium, bandit/pip-audit/schemathesis, fetch-docs; built from branch devbox-harness-tools) | `apps/ai-agent/devbox.yaml` | set the tag back to `3c3e3d382ac8e13e8a8d5a7b79e85afc993b57cd` |
| llama-server `-ub 2048 --spec-draft-n-ubatch 512`: prompt reading ~280 -> ~790 tok/s, same VRAM and generation speed (benchmarked 5 configs) | WSL `/etc/llama/llama-server.env`, local-ai-agent `pc/llama/llama-server.env` | restore `/etc/llama/llama-server.env.bak-20261031-ub`, `systemctl restart llama-server` |
| PC SSH port 2222 -> 2223 so OpenShift Local (CRC) can use 2222: WSL `/etc/ssh/sshd_config.d/ai.conf`, portproxy 8080/2223 (2222 rule deleted), firewall rule "WSL llama-server + sshd (LAN)" ports 8080,2223, `ai-power.ps1` `$Ports`; devbox NetworkPolicy egress to the PC on 8080/2223 | PC, `apps/ai-agent/devbox.yaml`, local-ai-agent repo | restore `/etc/ssh/sshd_config.d/ai.conf.bak-2222` and restart ssh, `netsh interface portproxy add v4tov4 listenport=2222 listenaddress=0.0.0.0 connectport=2222 connectaddress=<WSL IP>`, firewall ports back to 8080,2222, revert the policy port and the repo commit |
| Off-site backup success notification: after a successful run the CronJob posts "B2 backup ok" to the ntfy topic (new ExternalSecret `offsite-backup-ntfy` from OpenBao `monitoring/ntfy`, key `url`; best effort, a failed ping doesn't fail the job). Failures/misses stay with Prometheus (`BackupJobFailed`, `OffsiteBackupStale`) | `apps/backup-offsite/` | revert the commit (removes the `wget` block, the `NTFY_URL` env and the ExternalSecret) |
| scrum-agent (github.com/cecedabro/scrum-agent, school team Scrum bot): new namespace `scrum-agent` (restricted PSA): web Deployment + worker Deployment + 10-min tick CronJob + Postgres 16 StatefulSet (5 Gi Longhorn, in the nightly backup + B2), ExternalSecrets from OpenBao `scrum-agent/app` + `scrum-agent/db`, reusing `ai-agent/devbox` LLAMA_API_KEY and `ai-agent/waker` WAKER_TOKEN; default-deny egress (DNS, db, PC 8080, waker 9009, public 443), Flux ImageRepository/ImagePolicy `scrum-agent`. Public hostname via the Cloudflare tunnel route added by hand | `apps/scrum-agent/`, `apps/flux/image-automation.yaml`, `apps/kustomization.yaml` | remove `- scrum-agent` from `apps/kustomization.yaml` and the two image objects, `kubectl delete ns scrum-agent` (Flux prune is off), delete the tunnel route and the OpenBao `scrum-agent/*` secrets |
| scrum-agent worker started via `python -c "from app.worker import main; main()"` because image v0.1.0 has no `__main__` guard (`python -m app.worker` exited at once); revert to `python -m app.worker` when the app repo fixes it | `apps/scrum-agent/worker.yaml` | set the command back to `[python, -m, app.worker]` |
| scrum-agent image v1.0.0 (Flux; the release workflow bumped to 1.0.0 by mistake, same code as intended 0.1.1) has the `__main__` guard: worker command back to `python -m app.worker` | `apps/scrum-agent/worker.yaml` | set the command to `[python, -c, "from app.worker import main; main()"]` (only needed on v0.1.0) |
| devbox image bumped to `db7631b` (local-ai-agent main after PR #3: agent-loop default `--max-hours` 10 -> 24, plus the SSH port 2223 entrypoint); restarts devbox-0 | `apps/ai-agent/devbox.yaml` | set the image tag back to `c9df16025d71ee10bfbfbeb20005c9e51ed49e56` |
| woodshed (github.com/cecedabro/woodshed, guitar practice app): new namespace `woodshed` (restricted PSA): app Deployment (alembic migrate init container) + Postgres 16 StatefulSet (5 Gi) + 20 Gi media PVC (both Longhorn, in the nightly backup + B2), default-deny egress (DNS, db, public 443 for MusicBrainz/Cover Art Archive/archive.org), Ingress `guitar.home.cedricschippers.dev` (LAN + Tailscale), Flux ImageRepository/ImagePolicy `woodshed` (public package, plain X.Y.Z tags, auto-update on every release), Homepage entry. Secrets `woodshed-app` / `woodshed-db` were created by hand with kubectl (random values; NOT in OpenBao, no ExternalSecret; read the login with `kubectl -n woodshed get secret woodshed-app -o jsonpath='{.data.APP_PASSWORD}' \| base64 -d`). No Traefik body-limit middleware: Traefik has no default cap, so 100 MB uploads pass | `apps/woodshed/`, `apps/flux/image-automation.yaml`, `apps/kustomization.yaml`, `apps/homepage/values.yaml` | remove `- woodshed` from `apps/kustomization.yaml` and the two image objects + Homepage entry, `kubectl delete ns woodshed` (Flux prune is off) |
| agent-status service (local-ai-agent `status/`): Deployment + 1 Gi Longhorn PVC (SQLite) + Service + NetworkPolicy + Ingress `agent-status.home.cedricschippers.dev` (LAN + Tailscale, reads open, writes/chat need the token) in `ai-agent`; image pinned by commit sha, bump by hand. Secret `agent-status` (STATUS_TOKEN, GATEWAY_CLIENTS, LLAMA_API_KEY copied from `devbox`) created by hand with kubectl, not OpenBao. Homepage entry. Devbox wiring (STATUS_URL etc.) and the PC `--metrics` flag come later | `apps/ai-agent/status.yaml`, `apps/ai-agent/kustomization.yaml`, `apps/homepage/values.yaml` | remove `- status.yaml` from `apps/ai-agent/kustomization.yaml`, delete the objects and the PVC `agent-status-data`, `kubectl -n ai-agent delete secret agent-status` |
| devbox wired to agent-status (env `STATUS_URL`, `QUEUE_OWNERS`, `STATUS_TOKEN` from Secret `agent-status`, NetworkPolicy egress to agent-status:8080) and image bumped to `dc3688c` (main after PR #9 selftest fix + PR #10 SSH port 2223); restarts devbox-0, starts `agent-queue` in tmux window `queue` | `apps/ai-agent/devbox.yaml` | revert the commit (image back to `db7631b5cc5ce6ba9403eef6079bff404bc567c1`); live `~/.ssh/config` then needs `Port 2223` again |
| agent-status image bumped to `7abc6c0` (PR #11, new look); DB on the PVC is kept | `apps/ai-agent/status.yaml` | set the tag back to `2751ad2e7fd2660fd49ae5498ee561bf1f1ff46c` |
| agent-status now follows Flux image automation (ImageRepository/ImagePolicy `agent-status`, plain X.Y.Z tags from the status-image workflow); live moves from `7abc6c0` to 0.1.1. The devbox image stays pinned by hand | `apps/ai-agent/status.yaml`, `apps/flux/image-automation.yaml` | remove the marker comment and the two image objects, pin the tag by hand |
| agent-status: env `ADMIN_USER=cedric` + `ADMIN_PASSWORD` (random, added to Secret `agent-status` by hand; read it with `kubectl -n ai-agent get secret agent-status -o jsonpath='{.data.ADMIN_PASSWORD}' \| base64 -d`) for the first admin of the coming accounts feature; ignored by versions without it | `apps/ai-agent/status.yaml` | remove the two env lines, `kubectl -n ai-agent patch secret agent-status --type json -p '[{"op":"remove","path":"/data/ADMIN_PASSWORD"}]'` |
| PC: `--metrics` added to `EXTRA_ARGS` in `/etc/llama/llama-server.env` (WSL) and llama-server restarted (token-speed panel on the status page); devbox image bumped to `c11592c` (agent-loop pause between tasks, branch names from the plan title, agent-queue repo list; restarts devbox-0) | PC (WSL), `apps/ai-agent/devbox.yaml` | `cp /etc/llama/llama-server.env.bak-nometrics /etc/llama/llama-server.env` + `systemctl restart llama-server`; set the devbox tag back to `dc3688c5d84b110e48290acb64fcb635409d9889` |
| devbox OpenCode (`~/.config/opencode/opencode.json` on the PVC, provider `pc`) points at the agent-status gateway (`http://agent-status.ai-agent.svc.cluster.local:8080/v1`, agent-loop key) instead of llama-server directly; backup `opencode.json.bak-before-gateway` | devbox PVC | `cp ~/.config/opencode/opencode.json.bak-before-gateway ~/.config/opencode/opencode.json` |
| devbox image bumped to `fdea41d` (worker with "stop now"); restarts devbox-0 (nothing was running) | `apps/ai-agent/devbox.yaml` | set the tag back to `c11592c6c3aa7f1255df1227c15fb4cc15afb4d3` |
| devbox updates itself when idle: StatefulSet `updateStrategy: OnDelete` + Flux ImageRepository/ImagePolicy `agent-devbox` (plain X.Y.Z tags) with a marker on the image; CronJob `devbox-rollout` (every 5 min, ServiceAccount limited to get statefulset/devbox and get/delete pod devbox-0) reports "update pending" to agent-status `/api/devbox` (no new jobs start meanwhile) and deletes devbox-0 only when no job runs and nobody holds the model lease; the rollout pod may reach agent-status:8080 | `apps/ai-agent/devbox.yaml`, `apps/ai-agent/devbox-rollout.yaml`, `apps/ai-agent/status.yaml`, `apps/ai-agent/kustomization.yaml`, `apps/flux/image-automation.yaml` | remove `- devbox-rollout.yaml` from the kustomization (+ delete CronJob, Role, RoleBinding, ServiceAccount, ConfigMap), drop the marker and `updateStrategy`, delete the two `agent-devbox` image objects, pin the tag by hand |
| devbox-rollout script retries its connections (10 x 3 s): scheduled runs failed with "connection refused" right after pod start (NetworkPolicy not yet programmed), manual runs passed | `apps/ai-agent/devbox-rollout.yaml` | revert the commit |
| dewdrop (chat front end, local-ai-agent `chat/`): namespace `dewdrop` (restricted PSA), Deployment :8080 + 2 Gi Longhorn PVC (SQLite, in the nightly backup + B2) + Service :80 + NetworkPolicy (egress only DNS + agent-status:8080; ingress Cloudflare/Traefik/LAN), Flux ImageRepository/ImagePolicy `dewdrop` (plain X.Y.Z tags, auto-update), agent-status ingress policy allows the namespace, Homepage entry. Secret `dewdrop` (GATEWAY_KEY = the `chat` key from agent-status GATEWAY_CLIENTS, ADMIN_PASSWORD random) created by hand with kubectl. Public hostname dewdrop.cedricschippers.dev: Cloudflare Access app + tunnel route made by hand in the dashboard | `apps/dewdrop/`, `apps/ai-agent/status.yaml`, `apps/flux/image-automation.yaml`, `apps/kustomization.yaml`, `apps/homepage/values.yaml` | delete the Cloudflare route and Access app, remove `- dewdrop` from `apps/kustomization.yaml`, the two image objects, the Homepage entry and the status.yaml namespaceSelector, `kubectl delete ns dewdrop` (Flux prune is off) |
| Dewdrop round 2 (approved by Cédric): passkey env `RP_ID`/`ORIGIN` + `SEARXNG_URL` on dewdrop; `CHAT_URL` on agent-status; new private SearXNG in namespace `searxng` (pinned image `2026.11.17-b99cbbdbfb30e`-style tag, JSON output, limiter off, cluster-internal only, Secret `searxng` SEARXNG_SECRET created by hand); dewdrop egress widened to SearXNG + public TCP 80/443 (private ranges excluded), SearXNG ingress only from dewdrop | `apps/searxng/`, `apps/dewdrop/`, `apps/ai-agent/status.yaml`, `apps/kustomization.yaml` | revert the commit, `kubectl delete ns searxng`, delete the secret |
| devbox git identity: `GIT_AUTHOR_NAME` "Dewdrop - agent", `GIT_AUTHOR_EMAIL` `358922071+dewdrop-agent@users.noreply.github.com` (GitHub account dewdrop-agent) instead of `local-agent@users.noreply.github.com`, which GitHub links to the unrelated user Local-Agent; devbox-0 restarted by hand when idle (an env/ConfigMap change does not trigger the rollout job). Pushes still use the existing token | `apps/ai-agent/devbox.yaml` | set the two values back to `local-agent` / `local-agent@users.noreply.github.com` and restart devbox-0 when idle |
| Homepage as a home-screen app: custom icon (house with colour tiles) for iPhone/Android. ConfigMap `homepage-pwa` (stored in `apps/homepage/pwa/pwa-configmap.yaml` (base64; Flux drops *.png files from its source artifact)) mounted over `/app/public/apple-touch-icon.png`, `android-chrome-*.png`, `favicon-*.png` via `persistence.pwa` in the Helm values. The manifest (standalone, name, colours) was already served by Homepage | `apps/kustomization.yaml`, `apps/homepage/values.yaml`, `apps/homepage/pwa/pwa-configmap.yaml` | revert the commit; Homepage then shows its stock icons again (phones keep the old icon until re-added) |
| weatherstation (garden/weather app, repo cecedabro/weatherstation): namespace `weatherstation` (restricted PSA), Deployment (uid 10001, Recreate, migrate init container, not on gpu-01) + Service :80 + 1 Gi Longhorn PVC for sighting photos at `/data/media`, Postgres 16 StatefulSet + 5 Gi PVC, NetworkPolicy (ingress Traefik/cloudflare/Homepage/monitoring/LAN/Tailscale, egress only DNS + postgres), Ingress `weatherstation.home.cedricschippers.dev`, Flux ImageRepository/ImagePolicy `weatherstation` (tags are `vX.Y.Z`), Homepage entry under Projects. Secrets `weatherstation-db` and `weatherstation-app` (DATABASE_URL, INGEST_TOKEN, SESSION_SECRET, ADMIN_USER=cedric, random ADMIN_PASSWORD) created by hand with kubectl: not in git or OpenBao, not restored on a rebuild; read the password with `kubectl -n weatherstation get secret weatherstation-app -o jsonpath='{.data.ADMIN_PASSWORD}' \| base64 -d`. Public hostname weatherstation.cedricschippers.dev is for Cédric to add in Cloudflare | `apps/weatherstation/`, `apps/kustomization.yaml`, `apps/flux/image-automation.yaml`, `apps/homepage/values.yaml` | remove `- weatherstation` from `apps/kustomization.yaml` and `kubectl delete ns weatherstation` (deletes the DB and photos; they are in the nightly Longhorn backup), delete the two Flux image objects and the Homepage entry |
| Second survival world "Cedrics Survival 2": plain Deployment `minecraft-survival2` (same image digest as the other servers, 0.5-2 CPU, 1-2 Gi, pinned to worker-01, TCP probes in the manifest) + 2 Gi Longhorn PVC `minecraft-survival2-datadir` + LoadBalancer `minecraft-survival2-nethernet` 192.168.50.115 (TCP 19132, UDP 32000-32019, LAN only). After first start `transport=nethernet` and `server-udp-ports=192.168.50.115:32000-32019:32000-32019` and `allow-list=false` were set; difficulty later changed normal -> easy at the user's request (env `DIFFICULTY` in the manifest + `difficulty easy` live; keepinventory gamerule set live, stored in the world) (the image defaults to allow-list=true: "not invited"; env `WHITE_LIST` empty keeps it off) to /data/server.properties by hand. Included in the Monday 06:00 restart job (that is how it gets new Bedrock versions) | `apps/minecraft/survival2.yaml`, `apps/minecraft/cronjob-restart.yaml`, `apps/kustomization.yaml` | remove `- minecraft/survival2.yaml` from `apps/kustomization.yaml`, delete the restart line, then `kubectl -n minecraft delete deploy,svc,pvc -l app=minecraft-survival2` (the PVC is the world) |
| qBittorrent options changed in its web UI (stored in the PVC `/config/qBittorrent/qBittorrent.conf`, not in git): Advanced > Network interface `Any interface` -> `tun0` (peer traffic only over the VPN, doubles as kill switch), and "Reannounce to all trackers when IP or port changed" switched on. Done after the 2026-12-09 stall, see incident file | live (qBittorrent config on PVC) | qBittorrent > Options > Advanced: Network interface back to "Any interface", untick the reannounce box; or restore `/config/qBittorrent/qBittorrent.conf` from the Longhorn backup |
| Bazarr settings changed via its API (stored in the PVC `/config/config/config.yaml`, not in git; backup `config.yaml.bak-20261210` in the same folder): languages Dutch and Turkish enabled, new language profile 2 "English + Dutch + Turkish" assigned to movie Haps (Radarr id 113 only, default profile stays English), provider `yifysubtitles` added next to `opensubtitlescom` (`podnapisi` was requested but did not show up as active). Turkish and English subtitles of Haps run through Bazarr's audio sync (shift about 0.13 s). No Dutch subtitle exists on those providers | live (Bazarr config on PVC) | Bazarr > Settings > Languages: set the movie's profile back to English and disable nl/tr; Providers: remove YIFY Subtitles; or restore `config.yaml.bak-20261210` and restart Bazarr |
| Game of Thrones S04: nine hand-downloaded episodes (E01-06, E08-10) moved from `/media/downloads/Game of Thrones S04/` into `/media/tv/Game of Thrones/Season 4/` with Sonarr's Manual Import (quality set to Bluray-2160p by hand because Sonarr guessed 720p). Sonarr's own season pack grab (`FLAME` 2160p, 138 GB) is still downloading and will fill E07 | live (Sonarr database and NAS files) | Move the files back to `/media/downloads/Game of Thrones S04/` and in Sonarr remove the episode files (Series > Game of Thrones > Season 4 > delete file) |
| Correction to the Game of Thrones S04 entry above: the nine hand-downloaded files imported earlier were sparse and empty (zero header, about 250 MB real data each), so they did not play. Replaced E01-E04 with the finished files of the Sonarr pack (`flame-...s04e01-04`), imported with Manual Import in copy mode (hardlinks, so the torrent keeps seeding). The empty files for E05, E06, E08, E09, E10 are still in `Season 4/` until the pack finishes and replaces them (E07 comes from the pack too) | live (Sonarr database and NAS files) | Delete the four hardlinks in `/media/tv/Game of Thrones/Season 4/` (the torrent copies in `/media/downloads` stay) |
| Planned full shutdown for a physical move (2026-12-11, about 21:40): Flux Kustomizations and HelmReleases suspended; all Deployments/StatefulSets in the app namespaces scaled to 0 (OpenBao last); cronjobs `devbox-rollout`, `scrum-agent-tick` and `minecraft-restart` suspended; Longhorn volumes all detached; nodes powered off with `kubectl debug node ... chroot /host systemctl poweroff` in the order gpu-01, worker-02, worker-01, cp-01 (cp-01 last, it is also the NAS). Replica counts are in `docs/maintenance/replicas-before-move-2026-12-11.txt` | cluster-wide (live state; nothing of this is in git except the notes) | Follow `docs/maintenance/README.md`: power on cp-01 first, then the others; resume Flux; un-suspend the three cronjobs; unseal OpenBao |
| Cluster started again after the move (2026-12-12): Flux resumed, three cronjobs un-suspended, the Helm-managed workloads that stayed at 0 scaled back to the counts in `docs/maintenance/replicas-before-move-2026-12-11.txt`. Minecraft survival and creative: removed the public IP entry from `server-udp-ports` in `/data/server.properties` on their PVCs (Bedrock 1.26.70.3 refuses mixed entries), backups `server.properties.bak-20261212`. See `docs/incidents/2026-12-12-minecraft-udp-ports-crashloop.md`. OpenBao is still sealed until the keys are entered | cluster-wide; PVC config for the two Minecraft servers (not in git) | Put the old line back from `server.properties.bak-20261212` (only works on Bedrock 1.26.66.1 or older) |
| Jellyfin transcoding: `apps/jellyfin/values.yaml` gets an `emptyDir` (10 Gi) mounted at `/transcode`; in `/config/config/encoding.xml` on the config volume (not in git): `TranscodingTempPath=/transcode`, `EnableThrottling=true`, `EnableSegmentDeletion=true`, `SegmentKeepSeconds=300`. Reason: `jellyfin-cache` hit 100% during 4K streams, see `docs/incidents/2026-12-12-jellyfin-cache-pvc-full.md` | Flux (HelmRelease jellyfin) + live file on the config PVC | Revert the commit; restore `encoding.xml.bak-20261212` in `/config/config/` and restart the pod |
| Game of Thrones S04 finished (2026-12-12): Sonarr had already imported all 10 episodes from the FLAME pack as hardlinks (torrent keeps seeding, no extra space). Renamed them with Sonarr's rename function to the same style as seasons 1-3 (`S04E01 - Two Swords.mkv`): naming config was switched to rename on with format `S{season:00}E{episode:00} - {Episode Title}`, applied to season 4 only, then restored to the original (rename off, `{Series Title} - S{season:00}E{episode:00} - {Episode Title} {Quality Full}`) | live (Sonarr database and NAS file names) | Rename the files back by hand if needed; the torrent copies in `/media/downloads` keep their original names |
| Ruilingen test copy (2026-12-15, requested by the Ruilingen.app session, owner approved in chat): new `apps/ruilingen-test/` (namespace, 1 Gi PVC `ruilingen-test-data`, ExternalSecret `ruilingen-test-app` from OpenBao `ruilingen/test`, Deployment + Service), `apps/network-policies/ruilingen-test.yaml`, ImagePolicy `ruilingen-test` in `apps/flux/image-automation.yaml` (follows every `main-<ts>-<sha>` build; the existing ImageUpdateAutomation updates `apps/ruilingen-test/deployment.yaml` through the marker). Changed from the reference: image pinned to the current tag instead of `:main`. Live, not in git: OpenBao secret `ruilingen/test` (new `SESSION_SECRET`, made-up `PLANNING_EMAIL`); Longhorn volume of the test PVC labelled `recurring-job-group.longhorn.io/metrics=enabled` so the daily backup skips it; Cloudflare hostname `test.ruilingen.app` and Access policy (done by the owner). | `git revert` the commit (prune is off, so also `kubectl delete ns ruilingen-test` and `kubectl -n flux-system delete imagepolicy ruilingen-test`); `bao kv metadata delete ruilingen/test`; remove the Cloudflare hostname and Access app |
| Ruilingen test copy now follows the `dev` branch instead of `main` (2026-12-15, same request, updated by the Ruilingen.app session): ImagePolicy `ruilingen-test` pattern is `^dev-(?P<ts>[0-9]{14})-[a-f0-9]+$`; image pinned to `dev-20261215111919-9d083b5`. | change the pattern back to `^main-...` in `apps/flux/image-automation.yaml` |
| Ruilingen test copy went live (2026-12-15): OpenBao secret `ruilingen/test` saved by the owner in the UI (not in git); ExternalSecret synced, pod 1/1 on a `dev-...` image, `demo-seed` (12 demo colleagues) and `admin-link` run in the pod. Cloudflare hostname and Access app done by the owner in the dashboard. | see the entry above |

| Postgres for the Ruilingen test copy (2026-12-15, owner approved; the app side is built by the Ruilingen.app session): `apps/ruilingen-test/postgres.yaml` (StatefulSet + Service `ruilingen-test-db`, postgres:16.15, 2 Gi) and `externalsecret-db.yaml` (OpenBao `ruilingen/test-db`: POSTGRES_DB/USER/PASSWORD, created by the owner, not in git). `apps/network-policies/ruilingen-test.yaml`: `default-ingress` now excludes the DB pod; new `db-ingress` lets only pods labelled `app=ruilingen-test` or `ruilingen-db-client=true` reach 5432. The app itself is not changed yet. Test DB volume: Longhorn backup labels changed live like the test data volume (see above). | `git revert` the commit, then `kubectl -n ruilingen-test delete sts ruilingen-test-db svc ruilingen-test-db externalsecret ruilingen-test-db networkpolicy db-ingress pvc data-ruilingen-test-db-0` and `bao kv metadata delete ruilingen/test-db` |
| Ruilingen test copy switched to the Postgres layout (2026-12-15, step 1 of the SQLite -> Postgres rehearsal): `apps/ruilingen-test/deployment.yaml` replaced by the PR #19 version (RollingUpdate, no `/data` mount, no SQLite `DATABASE_URL`, PodDisruptionBudget), temporarily at `replicas: 0`; `externalsecret.yaml` now builds `DATABASE_URL` from OpenBao `ruilingen/test-db`. Old PVC `ruilingen-test-data` is kept until the owner confirms the move. Next: merge of PR #19, one-off move Job by hand, then `replicas: 2`. | `git revert` this commit; the old Deployment used `/data` and `DATABASE_URL=sqlite:////data/ruilingen.db` |
| Ruilingen test copy now runs on Postgres (2026-12-15, step 2 of the rehearsal): PR #19 merged; one-off Job `ruilingen-test-move-from-sqlite` (from the PR, not in git) copied the SQLite data (app_settings 4, users 13, invite_links 1, listings 21, login_tokens 1, reactions 9; row counts equal). The first run failed with "unable to open database file" (read-only mount, SQLite needs write access for WAL); the second copied `/old/ruilingen.db` to `/tmp` first. `apps/ruilingen-test/deployment.yaml` back to `replicas: 2`. Old PVC `ruilingen-test-data` kept until the owner confirms. | scale the Deployment to 0, `git revert` the layout commits, restore `/data` + SQLite env; the old volume is untouched |
