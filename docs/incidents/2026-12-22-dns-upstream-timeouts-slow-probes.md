# All probes slow for ~20 min at 06:00 (upstream DNS timeouts)

- **Date noticed:** 2026-12-22 (06:00 to 06:20 CET, seen on the Grafana "Public sites: response time" panel)
- **Status:** Cause unknown (upstream, outside the cluster)
- **Affected:** every probed site, public and internal, plus WAN and DNS probes. No site was down.
- **Noticed by:** user, on the Apps and uptime dashboard

## Symptom
Response time of all five public sites jumped from ~0.1 s to 2-5 s between about 06:00 and 06:20, then went
back to normal. Smaller one-off spikes later (04:20, 09:35, ~10:10, ~10:30), each a single probe.

## Impact
Slower page loads for ~20 minutes. `probe_success` stayed 1 for every site the whole time, so no alert fired
(PublicSiteDown needs a failure for 5 min).

## Investigation
- Zoomed to 15 s steps over 06:00-06:25. Internal probes (`*.home.cedricschippers.dev`) were slow too,
  and so were the WAN probes (www.cloudflare.com up to 9.4 s, www.google.com 4.3 s). So not the tunnel,
  not one app.
- Durations were almost exactly 2 s, 4 s, 5 s: typical DNS resolver timeouts and retries.
  `probe_dns_lookup_time_seconds` was 2-5 s for most probes (phase "connect" for the public ones).
- DNS probes to 1.1.1.1 and 9.9.9.9 failed outright for a few probes (06:08-06:15); CoreDNS (10.43.0.10)
  answered but with up to 4 s latency at 06:12-06:15.
- CoreDNS log has many `read udp 10.42.0.248:...->1.1.1.1:53: i/o timeout` (also to 8.8.8.8): its upstream
  queries were being lost.
- Ruled out: node CPU (never above 50 %), iowait (none above 10 %), network throughput (no burst),
  node reboots (uptimes 1.5 to 10 days, none reset). Monitoring changes were not running at that time
  (Loki/Alloy had been up for hours; Alloy only reads local logs).

## Cause
Unknown. Evidence points at the path from the nodes to the internet (router/ISP/upstream resolvers): UDP
DNS to three independent resolvers timed out at once while the cluster and nodes were idle.
Hypothesis only; no router logs checked.

## Fix
None needed; it recovered by itself. No cluster change.

## Verification
Probe durations back to ~0.1 s after 06:20 (Grafana "Apps and uptime").

## Next time (quick check + fix)
1. Panel shows every probe slow at once, including WAN: check the DNS lookup phase
   (`probe_dns_lookup_time_seconds`) and `kubectl -n kube-system logs deploy/coredns | grep timeout`.
2. If upstream timeouts: it is the router/ISP, not the cluster. Check the router log and uplink for that time.
3. If it keeps recurring: consider a second DNS forwarder path or a local caching resolver on the router.

## Prevention / follow-ups
- proposed: alert on `probe_dns_lookup_time_seconds` or ClusterDnsFailing for latency (not only failure).
- proposed: look at the router's log around 06:00 if it recurs.

## Recurrences
- (none yet)
