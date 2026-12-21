# Monitoring upgrade plan

Status: **plan only, nothing deployed** (written 2026-12-21). Every step below is a cluster change: log it in
`docs/changes-2026-10.md` with undo steps when it is done.

## Where we are (checked 2026-12-21)

- Prometheus (chart `prometheus` 29.27.0): 40 targets up (6 nodes via node-exporter, cadvisor, kube-state-metrics,
  Longhorn, API server, pushgateway). ~232k series, retention 15d, 10 Gi volume 62 % full.
- Alertmanager to ntfy, 12 alert rules (nodes, workloads, OpenBao sealed, Longhorn).
- Grafana (chart `grafana` 10.5.15): runs, datasource `prometheus` works, **zero dashboards**.
- Nothing collects: GPU, Jellyfin, qBittorrent, *arr apps, SMART disk health, uptime of public sites.
- The Longhorn `daily-backup` job covers volumes in the `default` group; not yet checked whether the Prometheus and
  Grafana volumes are in it.

## Goal

Open Grafana and see something useful. Get alerted on the failures we already know about (bad SSD sectors on
worker-01, NAS disks with no redundancy, GPU use) before they hurt.

## Phases

Each phase is its own commit and change-log row, and is safe to stop after.

### Phase 1: dashboards in git (about 30 min, low risk)

- In `apps/grafana/values.yaml` add `dashboardProviders` plus `dashboards` (`gnetId` + `revision`, datasource
  `Prometheus`). Candidates (confirm the id and a pinned revision when building):
  Node Exporter Full (1860), Kubernetes pods / namespaces (kube-state-metrics based), Longhorn (13032),
  Alertmanager overview, Prometheus 2.0 overview.
- Needs outbound access to grafana.com on first start (init download). If that is blocked, put the JSON in a
  ConfigMap instead.
- Done when: the dashboards list is not empty, node CPU/memory/disk for all six nodes shows data, Longhorn
  volume health shows.
- Undo: revert the commit; the Grafana volume keeps nothing that matters for provisioned dashboards.

### Phase 2: GPU metrics on k3s-gpu-01 (about 30 min, low-medium risk)

- Deploy the NVIDIA DCGM exporter as a DaemonSet pinned to `k3s-gpu-01` with `runtimeClassName: nvidia` (the
  `nvidia` runtime class exists) and add a scrape job. A plain `nvidia-smi` based exporter is the fallback if DCGM
  does not support the GTX 1070 (Pascal) well; check this first.
- Do NOT request `nvidia.com/gpu` for it: the device plugin hands the GPU out per request and it must not take
  Jellyfin's. If the runtime class alone is not enough, use the fallback.
- Add a GPU dashboard: utilisation, encoder, decoder, memory, power, temperature.
- Done when: the dashboard shows data and a Jellyfin transcode moves the encoder line.
- Risk: touching the GPU node. Check Jellyfin still has its GPU (`nvidia-smi` inside the pod) afterwards.
- Undo: remove the DaemonSet and scrape job.

### Phase 3: disk health (SMART) on every node (about 1 h, medium risk)

- `smartctl_exporter` as a privileged DaemonSet (needs `/dev` access), or the node-exporter textfile collector
  fed by a small `smartctl` script. Cover all boot SSDs, the cp-01 NVMe and the four NAS disks.
- Alerts: any increase of reallocated or pending sectors (worker-01 has 2 + 2 today, so it will fire once: that is
  the point, then silence it with a note), NVMe percentage used above 80 %, drive temperature above 55 C.
- Done when: all disks report and the alert fires on a test rule.
- Risk: privileged pods. Pin to the labelled nodes, no network exposure beyond the scrape port.
- Undo: delete the DaemonSet and rules.

### Phase 4: app metrics and uptime (about 2 h)

- `exportarr` for Sonarr, Radarr, Readarr, Prowlarr, Bazarr (each needs its API key from the app's own secret,
  never in git: use ExternalSecret/OpenBao or an existing Secret reference).
- qBittorrent exporter, with an alert for the VPN: `tun0` missing means the torrent client has no safe route.
  (Open item from earlier.)
- Jellyfin: built-in `/metrics` if enabled, otherwise skip.
- Uptime: blackbox exporter probing the public hostnames (ruilingen.app, test.ruilingen.app, the Homepage,
  Jellyfin) and the internal ones, with alerts for failed probes and for certificates expiring in under 14 days.
- Done when: each app has a panel and the VPN alert fires when `tun0` is simulated away on a test copy, not on
  the live pod.

### Phase 5: keep it healthy

- Add the Prometheus and Grafana volumes to the Longhorn backup group if they are not in it (check labels first).
- Watch the Prometheus disk: it is 62 % full before any of the above. Raise the volume to 20 Gi or add
  `retention.size` before Phase 4.
- Alert on Prometheus disk usage, failed scrapes (`up == 0` for 10 min) and Grafana being down.
- One small "Cluster overview" dashboard as the Homepage link target.

## Order and dependencies

1 then 2 (the answer to the Jellyfin GPU question), then 3 (hardware risk is the most urgent real finding), then 4,
then 5. Phase 5's storage check should come before Phase 4 if disk use passes 75 %.

## Open decisions for the owner

- Which phases to do now (suggested: 1 and 2 first).
- Whether alerts for the app metrics should go to the same ntfy topic or a separate low-priority one.
- Whether a failed-probe alert for the public sites should be critical (phone buzz) or only a warning.

## Not in scope

Long-term storage (Thanos/Mimir), log collection (Loki). Could be a later plan if wanted.
