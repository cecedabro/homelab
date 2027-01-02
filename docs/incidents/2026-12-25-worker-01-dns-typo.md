# A DNS server on k3s-worker-01 does not exist (1.1.1.111)

- **Date noticed:** 2026-12-25
- **Status:** Fixed
- **Affected:** programs on `k3s-worker-01` itself, such as pulling images. Pods are not affected while CoreDNS runs elsewhere
- **Noticed by:** Claude, while collecting DNS servers for the atlas

## Symptom
The first DNS server in `/etc/resolv.conf` on `k3s-worker-01` is `1.1.1.111`. It never answers. The second one, `8.8.8.8`, works.

## Impact
Every lookup by the node itself can first wait up to 5 seconds. No outage was seen. If CoreDNS (one pod, now on
`k3s-cp-01`) moves to this node, lookups of outside names by all apps would get slow, because CoreDNS uses the DNS servers of its node.

## Investigation
- Compared all nodes: `kubectl exec -n monitoring <node-exporter pod> -- cat /etc/resolv.conf`. cp-01, worker-02 and
  gpu-01 use `1.1.1.1` + `8.8.8.8`, worker-03 and worker-04 use the router, worker-01 uses `1.1.1.111` + `8.8.8.8`.
- From the pod on worker-01: `nslookup ghcr.io 1.1.1.111` gives "connection timed out; no servers could be reached"
  after 5.00 s; `1.1.1.1` and `8.8.8.8` answer at once.
- Not the cause of [the slow probes on 2026-12-22](2026-12-22-dns-upstream-timeouts-slow-probes.md): CoreDNS was on another node.

## Cause
Most likely a typo for `1.1.1.1` when the node was installed. Not proven: nobody noted it down.

## Fix
2026-12-25, approved and run by Cédric (it needs the sudo password): a small script changed the address in the network files under `/etc/netplan/`
(and cloud-init's copy, if it has one), checked them with `netplan generate`, and changed the running setting with `resolvectl`. No network restart.
Old files: `/root/dns-fix-backup` on worker-01.

## Verification
`resolvectl dns eno1` and `/etc/resolv.conf` on worker-01 show `1.1.1.1` and `8.8.8.8`, and `ghcr.io` is found. Still right after the reboot of 2027-01-02.

## Next time (quick check + fix)
1. Slow image pulls on one node only: look at `/etc/resolv.conf` there and try each server with `nslookup ghcr.io <server>`.
2. Correct the address in netplan.

## Prevention / follow-ups
- done: the atlas compares the DNS servers of all nodes with a list of known ones, and shows strangers under Gaps.
- proposed: the same DNS servers on all nodes.

## Recurrences
- (none yet)
