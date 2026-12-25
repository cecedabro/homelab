#!/usr/bin/env bash
# Reads the live cluster (read-only) into a folder of JSON files for build.py.
# Secrets: only names, types and key names are read out, never values. Usage: collect.sh <folder>
set -uo pipefail
OUT=${1:?usage: collect.sh <folder>}; mkdir -p "$OUT"; rm -f "$OUT"/*.json "$OUT"/*.tsv "$OUT"/*.txt "$OUT"/*.err
KINDS="nodes namespaces pods deployments statefulsets daemonsets cronjobs services endpointslices ingresses networkpolicies persistentvolumeclaims persistentvolumes storageclasses serviceaccounts roles rolebindings clusterroles clusterrolebindings
helmreleases.helm.toolkit.fluxcd.io helmcharts.source.toolkit.fluxcd.io helmrepositories.source.toolkit.fluxcd.io kustomizations.kustomize.toolkit.fluxcd.io gitrepositories.source.toolkit.fluxcd.io
imagerepositories.image.toolkit.fluxcd.io imagepolicies.image.toolkit.fluxcd.io imageupdateautomations.image.toolkit.fluxcd.io
externalsecrets.external-secrets.io clustersecretstores.external-secrets.io certificates.cert-manager.io clusterissuers.cert-manager.io
ipaddresspools.metallb.io l2advertisements.metallb.io middlewares.traefik.io
volumes.longhorn.io replicas.longhorn.io nodes.longhorn.io backuptargets.longhorn.io recurringjobs.longhorn.io backupvolumes.longhorn.io settings.longhorn.io plans.upgrade.cattle.io ingressclasses runtimeclasses"
python3 "$(dirname "$0")/connections.py" "$OUT" & CONN=$!
get(){ kubectl get "$1" -A -o json --request-timeout=60s 2>"$OUT/$1.err" | jq -c 'del(.items[].metadata.managedFields, .items[].metadata.annotations["kubectl.kubernetes.io/last-applied-configuration"])' > "$OUT/$1.json" || echo "FAILED $1"; [ -s "$OUT/$1.err" ] || rm -f "$OUT/$1.err"; }
export -f get; export OUT
printf '%s\n' $KINDS | xargs -P 6 -I{} bash -c 'get {}'
# secrets and configmaps: names and key names only, the template never touches a value
T='{{range .items}}{{.metadata.namespace}}{{"\t"}}{{.metadata.name}}{{"\t"}}{{if .type}}{{.type}}{{end}}{{"\t"}}{{range $k,$v := .data}}{{$k}},{{end}}{{"\t"}}{{range .metadata.ownerReferences}}{{.kind}}/{{.name}},{{end}}{{"\t"}}{{range $k,$v := .metadata.labels}}{{$k}}={{$v}},{{end}}{{"\n"}}{{end}}'
kubectl get secrets -A -o go-template="$T" > "$OUT/secrets.tsv"; kubectl get configmaps -A -o go-template="$T" > "$OUT/configmaps.tsv"
kubectl get --raw /version > "$OUT/version.json"
# waits for everything except the connection reader, which takes the longest
wait_q(){ local j; for j in $(jobs -p); do [ "$j" = "$CONN" ] || wait "$j" 2>/dev/null; done; }
q(){ kubectl get --raw "/api/v1/namespaces/monitoring/services/prometheus-server:80/proxy/api/v1/query?query=$(jq -rn --arg q "$2" '$q|@uri')" > "$OUT/prom-$1.json" || echo "FAILED prom $1"; }
q dmi 'node_dmi_info' & q uname 'node_uname_info' & q cpu 'count by(instance,node,model_name)(node_cpu_info{model_name!=""})' & q disks 'node_disk_info{device!~"loop.*|dm-.*"}' &
q smart '{__name__=~"smart.*(info|temperature|power_on|wear|percentage|healthy|passed|reallocated).*"}' & q mem 'node_memory_MemTotal_bytes' & q netspeed 'node_network_speed_bytes{device!~"lo|veth.*|cni.*|flannel.*"}' & wait_q
q nics 'node_network_info{device!~"lo|veth.*|cni.*|flannel.*",operstate="up"}' & q gpu '{__name__=~"nvidia_smi.*(info|memory_total|name).*"}' & q fs 'node_filesystem_size_bytes{fstype!~"tmpfs|ramfs|overlay|squashfs"}' & q fsa 'node_filesystem_avail_bytes{fstype!~"tmpfs|ramfs|overlay|squashfs"}' &
q podmem 'sum by(namespace,pod)(container_memory_working_set_bytes{container!="",container!="POD"})' & q podcpu 'sum by(namespace,pod)(rate(container_cpu_usage_seconds_total{container!=""}[1h]))' & q temps 'node_hwmon_temp_celsius' & wait_q
kubectl get --raw "/api/v1/namespaces/monitoring/services/prometheus-server:80/proxy/api/v1/rules" > "$OUT/rules.json" &
kubectl get --raw "/api/v1/namespaces/monitoring/services/prometheus-server:80/proxy/api/v1/targets?state=active" > "$OUT/targets.json" & wait_q
# traffic: open connections per pod, totals per pod and web app, DNS servers per node, and how the VPN and the public names look from outside
q netout 'sum by(namespace,pod)(increase(container_network_transmit_bytes_total{interface="eth0",pod!=""}[1d]))' & q netin 'sum by(namespace,pod)(increase(container_network_receive_bytes_total{interface="eth0",pod!=""}[1d]))' & q webreq 'sum by(service)(increase(traefik_service_requests_total[1d]))' &
jq -r '.items[]|select(.metadata.name|test("prometheus-node-exporter"))|.metadata.name+" "+.spec.nodeName' "$OUT/pods.json" | while read -r p n; do
  kubectl -n monitoring exec "$p" </dev/null -- grep -h nameserver /etc/resolv.conf 2>/dev/null | awk -v n="$n" '{print n"\t"$2}'; done > "$OUT/dns-servers.tsv" &
kubectl -n kube-system get configmap coredns -o jsonpath='{.data.Corefile}' > "$OUT/corefile.txt" &
# the address itself is cut out, only the place and the kind of DNS stay
kubectl -n media logs deploy/qbittorrent -c gluetun 2>/dev/null | grep -E '\[ip getter\] Public IP address|ready and using DNS server' | tail -2 | sed -E 's/([0-9]{1,3}\.){3}[0-9]{1,3}/<address>/g; s/ - source:.*/)/' > "$OUT/vpn.txt" &
for h in $(grep -oE 'id: pub/[a-z0-9.-]+' "$(dirname "$0")/curated.yaml" | cut -d/ -f2) atlas.home.cedricschippers.dev; do dig +short +time=3 +tries=2 "$h" | grep -E '^[0-9.]+$' | awk -v h="$h" '{print h"\t"$1}'; done > "$OUT/public-dns.tsv" &
# programs that say in their own log that they report usage to their maker
{ kubectl -n monitoring logs ds/alloy -c alloy --tail=3000 2>/dev/null | grep -c "usage report sent with success" >/dev/null && echo "monitoring/alloy	kubectl logs ds/alloy -n monitoring	usage report sent with success"
  kubectl -n monitoring logs deploy/grafana -c grafana --tail=5000 2>/dev/null | grep -c "Usage stats are ready to report" >/dev/null && echo "monitoring/grafana	kubectl logs deploy/grafana -n monitoring	Usage stats are ready to report"; true; } > "$OUT/reports-home.tsv" &
wait_q
# hardware facts over SSH (needs the owner's key in the agent; skipped when it does not answer)
jq -r '.items[]|.metadata.name+" "+(.status.addresses[]|select(.type=="InternalIP").address)' "$OUT/nodes.json" > "$OUT/node-ips.txt"
while read -r n ip; do
  ssh -n -o BatchMode=yes -o ConnectTimeout=8 "cedric@$ip" 'echo "#lscpu"; LC_ALL=C lscpu | grep -E "^(Model name|CPU\(s\)|Core|Thread|Socket)"; echo "#lsblk"; lsblk -b -P -o NAME,MODEL,SIZE,ROTA,TRAN,TYPE,FSTYPE,MOUNTPOINT,PKNAME | grep -v -E "loop|VIRTUAL|/var/lib/kubelet"; echo "#exports"; grep -v "^#" /etc/exports 2>/dev/null; echo "#services"; systemctl list-units --type=service --state=running --no-legend --plain | awk "{print \$1}"; echo "#usb"; lsusb -t 2>/dev/null | grep -i storage; true' > "$OUT/host-$n.txt" 2>/dev/null || { rm -f "$OUT/host-$n.txt"; echo "no SSH facts for $n (Bitwarden locked?)"; } &
done < "$OUT/node-ips.txt"; wait
[ -s "$OUT/connections.json" ] || echo "FAILED connections"
date -u +%Y-%m-%dT%H:%M:%SZ > "$OUT/collected-at.txt"
ls "$OUT"/*.err 2>/dev/null | while read -r f; do echo "PROBLEM $f: $(head -c 200 "$f")"; done; echo "collected $(ls "$OUT" | wc -l | tr -d ' ') files, $(du -sh "$OUT" | cut -f1)"
