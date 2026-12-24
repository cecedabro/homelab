# Monitoring plan: a complete picture of the cluster

Status (2026-12-24): **phases 1 to 7 are built**; open are the outside heartbeat (dead-man switch) and the smaller points named per phase. What runs now: [architecture/maintenance-and-monitoring.md](architecture/maintenance-and-monitoring.md). Agreed at the start: Alerts share the existing ntfy topic; a failed public-site probe is critical (phone buzz); logging wanted (keep it off worker-02); no SNMP/UPS/smart plug known. Every step is a cluster change: log it in
`docs/changes/changes-2026-12.md` with undo steps when done. Hand-made secrets are not in git; say so in the log.

## Goal

Open Grafana and see, at a glance and without guessing: is every node, disk, pod, app and backup healthy; what
are they using; and what changed. Get a phone alert for the failures that matter, and no alert noise for the rest.

## 1. What exists today (checked 2026-12-21)

| Area | State |
|---|---|
| Prometheus (chart `prometheus` 29.27.0) | 40 targets up, ~232k series, retention 15 d, 10 Gi volume 62 % full (30 d and 20 Gi since 2026-12-24) |
| Alertmanager | to ntfy (normal + critical topic), 12 rules: node down/disk/memory/link speed, crash loops, pod not ready, OpenBao sealed, Longhorn |
| Grafana (chart `grafana` 10.5.15) | runs, Prometheus datasource OK, **zero dashboards** |
| Already scraped but never shown | node-exporter (incl. 18 `node_hwmon` temperature series, NFS client), cadvisor, kube-state-metrics, kubelet volume stats, Longhorn (61 metrics), **Traefik (18), cert-manager (18), Flux `gotk_*` (12)**, kube-dns, API server |
| Not scraped at all | GPU, SMART disk health, Jellyfin, qBittorrent, *arr apps, Postgres, external-secrets, MetalLB, OpenBao, cloudflared, descheduler, backup job results, uptime of public sites, router/switch, power |
| Logs | none kept (only `kubectl logs`, lost when a pod restarts) |
| Backups | Longhorn `daily-backup` runs; unchecked whether the Prometheus and Grafana volumes are in its group |

## 2. Coverage map: what a complete picture needs

Legend: OK = collected and alerted, DATA = collected, no dashboard or alert, GAP = not collected.

| Layer | What to see | Today | Phase |
|---|---|---|---|
| **Hardware** | CPU, memory, disk, network per node | DATA | 1 |
| | Temperatures, fans (`node_hwmon`) | DATA | 1, 3 |
| | SSD/HDD health (SMART), NVMe wear | GAP | 3 |
| | GPU use, encoder, memory, temp, power | GAP | 2 |
| | Power draw / UPS / cost | GAP | 6 |
| | NAS filesystem fill, NFS throughput, disk I/O | DATA | 1, 3 |
| **Network** | Node link speed (alerted) | OK | |
| | Router/switch, WAN up, internet speed, DNS | GAP | 6 |
| | MetalLB, Traefik requests/errors/latency | Traefik DATA, MetalLB GAP | 1, 4 |
| | Cloudflare tunnel up | GAP | 4 |
| **Cluster** | Nodes ready, pods, restarts, pending | DATA, partly alerted | 1 |
| | API server, scheduler, control plane (SQLite datastore) | DATA | 1 |
| | k3s datastore backup job success | GAP | 5 |
| | Flux reconcile status and failures | DATA | 1, 5 |
| | cert-manager certificate expiry | DATA | 1, 5 |
| | external-secrets sync, OpenBao seal and health | OpenBao sealed OK; ESO GAP | 4, 5 |
| **Storage** | Longhorn volume health, replicas, capacity | DATA, alerted | 1 |
| | PVC fill per app | DATA (kubelet volume stats) | 1, 5 |
| | Backup freshness: Longhorn daily, k3s, offsite B2, Postgres dumps | GAP | 5 |
| **Apps** | Jellyfin streams and transcodes | GAP | 2, 4 |
| | qBittorrent speed, queue, VPN `tun0` | GAP | 4 |
| | Sonarr, Radarr, Readarr, Prowlarr, Bazarr, Lidarr queues and health | GAP | 4 |
| | Postgres per app (Ruilingen + test): connections, size, replication lag | GAP | 4 |
| | Public/internal sites up, latency, TLS expiry | GAP | 4 |
| | Minecraft players, TPS | GAP | 6 |
| | Weatherstation / AI agent job health | GAP | 6 |
| **Meta** | Prometheus own disk, scrape failures, Grafana up | partial | 5 |
| | Logs (why did it restart?) | GAP | 7 |

## 3. Phases

Each phase is its own commit and change-log row and is safe to stop after. Order: 1, 2, 3, 5 (storage part first
if the Prometheus disk passes 75 %), 4, then optional 6 and 7.

### Phase 1: dashboards in git (about 45 min, low risk)

**Status: DONE 2026-12-21** (commit `870168c`). 12 pinned grafana.com dashboards + hand-built "Cluster overview" (folder Homelab); all overview panels return data for all six nodes. Known gaps carried to Phase 5: Alertmanager is not scraped (its dashboard is empty) and Flux `gotk_resource_info` is missing (needs kube-state-metrics custom-resource config), so the Flux dashboard is partial.

- In `apps/monitoring/grafana/values.yaml`: `dashboardProviders` + `dashboards` using `gnetId` with a pinned `revision`
  (datasource `Prometheus`, uid `prometheus`). Candidates, confirm id and revision when building:
  Node Exporter Full (1860), Kubernetes cluster/namespace/pod views (kube-state-metrics based), Longhorn (13032),
  Traefik 2 (4475 or the official), cert-manager, Flux cluster stats (the Flux repo dashboard JSON),
  Alertmanager, Prometheus overview.
- Needs outbound access to grafana.com at first start. If blocked, ship JSON in ConfigMaps.
- Add one hand-built **Cluster overview** dashboard (nodes ready, pods not ready, restarts 24 h, disk and memory
  top 5, backups last success, certs expiring, firing alerts). This is the Homepage link target.
- Done when: the dashboard list is not empty and every panel has data for all six nodes.
- Undo: revert the commit.

### Phase 2: GPU on k3s-gpu-01 (about 30 min, low-medium risk)

**Status: DONE 2026-12-21** (commits `f227d28` and the one before). DCGM does not support Pascal, so `nvidia_gpu_exporter` (nvidia-smi) is used; dashboard "GPU (k3s-gpu-01)". Tested with a synthetic NVENC job inside the Jellyfin pod: encoder 50 %, session count 1; Jellyfin pod unchanged, `nvidia-smi` in it works. The Jellyfin streams panel waits for Phase 4.

- DCGM exporter as a DaemonSet pinned to `k3s-gpu-01`, `runtimeClassName: nvidia` (exists). **Do not request
  `nvidia.com/gpu`**: the device plugin hands the GPU out per request and must keep it for Jellyfin. Check first
  whether DCGM supports the GTX 1070 (Pascal); fallback is an `nvidia-smi` based exporter.
- Dashboard: utilisation, encoder, decoder, memory, power, temperature, and a Jellyfin streams panel next to it.
- Done when: a Jellyfin transcode moves the encoder line. Afterwards check `nvidia-smi` inside Jellyfin still works.
- Undo: remove the DaemonSet and scrape job.

### Phase 3: hardware health (about 1.5 h, medium risk)

**Status: DONE 2026-12-21** (commits `9291200` to `534c892`). `smartctl_exporter` on all six nodes (privileged, hostPath `/dev`, owner approved), 10 disks incl. cp-01 NAS disks and NVMe (29 % used). Longhorn iSCSI devices and empty card-reader slots are filtered out in the start script. Dashboard "Hardware" and alert group `hardware` live; worker-01's 2+2 sectors are the baseline (the alert fires on growth). One test alert `MonitoringTest` sent through Alertmanager.

- `smartctl_exporter` as a privileged DaemonSet on every node (boot SSDs, cp-01 NVMe, the four NAS disks), or the
  node-exporter textfile collector fed by a `smartctl` script.
- Dashboard "Hardware": SMART status, reallocated/pending sectors, power-on hours, NVMe percentage used, spare,
  temperatures (SMART and `node_hwmon`), fan speed where available.
- Alerts: any increase of reallocated or pending sectors (worker-01 has 2 + 2 now: it fires once, then annotate),
  NVMe used above 80 %, drive above 55 C, SMART overall status not passed, node CPU temperature above a threshold.
- Risk: privileged pods. Pin to nodes, expose only the scrape port, NetworkPolicy restrict to Prometheus.
- Undo: delete the DaemonSet and rules.

### Phase 4: apps, networking and uptime (about 3 h, split in sub-steps)

**Status: MOSTLY DONE 2026-12-21/22.** Done: 4d blackbox probes + alerts (public site down is critical), 4b tun0 VPN alert (from cAdvisor, qBittorrent untouched), Jellyfin streams exporter, external-secrets scrape, Traefik panels, dashboard "Apps and uptime". Skipped by decision: Postgres exporter (owner: later, with the Ruilingen session), cloudflared metrics (probes cover the tunnel), MetalLB/OpenBao metrics (TLS-proxy/token auth). **Update 2026-12-22: arr exporters (4a) are DONE** (keys were added to OpenBao). Earlier note: the arr exporters (4a) waited for the owner: the owner puts the six API keys in OpenBao `secret/monitoring/exportarr` (properties sonarr, radarr, readarr, prowlarr, lidarr, bazarr); the finished manifest is ready (`exportarr.yaml.draft` in the session notes folder) and goes to `apps/monitoring/prometheus/exportarr.yaml`.

- 4a. `exportarr` for Sonarr, Radarr, Readarr, Prowlarr, Bazarr (and Lidarr when it exists). API keys via
  ExternalSecret from OpenBao or existing Secrets, never in git. Dashboard: queue size, missing, health warnings,
  indexer status.
- 4b. qBittorrent exporter: speed, queue, seeding, plus an alert when `tun0` is missing (open item, VPN safety).
  Alert tested on a copy, not the live pod.
- 4c. Postgres exporter for `ruilingen-db` and `ruilingen-test-db`: connections, database size, transaction rate,
  last dump age. Read-only monitoring user, password via OpenBao.
- 4d. Blackbox exporter: probe public hostnames (ruilingen.app and test, Homepage, Jellyfin, Seerr), internal
  ones, and TLS expiry; alerts for probe down 5 min and certificate under 14 days.
- 4e. Scrapes already available: MetalLB (speaker metrics), external-secrets (`/metrics`, add a PodMonitor-style
  annotation scrape), OpenBao (telemetry endpoint, needs a token or unauthenticated metrics setting: check),
  cloudflared (`--metrics` flag), descheduler. Dashboards for Traefik request rate, error rate, latency per router.
- Done when each app has a panel and each alert has been seen firing once in a safe test.

### Phase 5: backups, cluster safety and the monitoring stack itself (about 2 h)

**Status: DONE 2026-12-21 except the dead-man switch** (waits for the owner's healthchecks.io ping URL) **and the volume resize** (Longhorn refused 20 Gi: replica disk over-provisioned; see change log). Backup, cert, Flux, ExternalSecret, reboot, target-down and Prometheus-self alerts are live, plus inhibit rules and tuned repeat intervals.

Backups are the biggest "silent failure" risk, so this phase is as important as the dashboards.
- Backup freshness alerts: Longhorn recurring `daily-backup` last success, `k3s-datastore-backup`, nightly
  `offsite-backup` to B2 (note: two failed 60-day-old pods still sit in kube-system: clean up with the user's OK),
  `ruilingen-db-dump` last success and dump size. Use `kube_job_status_*` / CronJob last schedule from
  kube-state-metrics, plus a pushgateway timestamp from the jobs where needed.
- Alerts: Flux Kustomization/HelmRelease not ready 15 min, ImageUpdateAutomation failing, certificate renewal
  failing, ExternalSecret not synced, PVC above 85 % full, Longhorn volume degraded over 30 min, node reboot.
- Meta: Prometheus disk usage and `up == 0` for 10 min, Grafana down, Alertmanager failing to notify (watchdog).
  Add a dead-man switch: an always-firing alert to an external service so a dead Prometheus is noticed.
- Capacity: raise the Prometheus volume to 20 Gi and set `retention.size`; put the Prometheus and Grafana
  volumes in the Longhorn backup group if they are not (check labels first).
- Alert hygiene: severity levels, inhibit rules (node down silences its pods), `repeat_interval` tuned, runbook
  line in each summary.

### Phase 6 (optional): network, power and fun metrics

**Status: PARTLY DONE 2026-12-22.** DNS and internet probes + alerts are live. Not done: SNMP/power/UPS (no hardware), speed test, Minecraft exporter (NetherNet), weatherstation panels (not live): see the change log row of that day.

- Router/switch via SNMP exporter if the hardware supports SNMP; WAN and DNS probes; internet speed test every
  few hours. Smart plug or P1/energy meter into Grafana for watts and monthly cost. UPS (NUT) once one exists.
- Minecraft exporter (players, TPS), weatherstation data panels, AI agent job panels.

### Phase 7 (optional): logs

**Status: DONE 2026-12-22.** Loki (14 d, 10 Gi, worker-04) + Alloy on six nodes with minimal RBAC (pods, pods/log); data source "Loki", dashboard "Logs". Memory after: worker-02 54 %.

- Loki + Promtail (or Alloy), 7 to 14 days retention, on a Longhorn volume sized for it. Grafana "Explore" then
  answers "why did it restart". Check disk and RAM headroom first: workers have 7 to 8 GiB RAM and worker-02 is at
  71 %.

## 4. Success criteria for the whole plan

- One overview dashboard shows green/amber/red for nodes, disks, storage, backups, certs and apps.
- Every item marked GAP in section 2 has data and a dashboard panel, or a written reason why not.
- The known risks are alerted: bad SSD sectors, NAS disk failure, GPU use, VPN down, backup stale, cert expiring,
  Flux stuck, Postgres dump missing.
- A test alert reaches the phone, and a stopped Prometheus is noticed (dead-man switch).
- Each phase has a change-log row with undo steps; no secrets in git.

## 5. Risks and cautions

- New exporters add load: check worker-02 (71 % memory) and the Prometheus series count after each phase.
- Privileged pods (SMART) and anything touching the GPU node are the riskiest steps: one node at a time.
- Alert noise kills trust: add alerts per phase, not all at once; tune thresholds for a week.
- Grafana dashboards from grafana.com change: pin revisions; keep JSON in git if a revision disappears.

## 6. Decisions for the owner

1. Which phases now (suggested: 1, 2, then 3 and 5).
2. Do app-level alerts share the current ntfy topic or get a separate quiet one?
3. Should a failed public-site probe be critical (phone buzz) or only a warning?
4. Is logging (Phase 7) wanted, given the RAM headroom?
5. Is there a router/switch model that supports SNMP, and a smart plug or UPS to monitor power?

## Not in scope

Long-term metric storage (Thanos/Mimir), tracing, a second Prometheus for HA.
