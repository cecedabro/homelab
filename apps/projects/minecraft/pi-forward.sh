#!/usr/bin/env bash
# Runs ON the relay Pi as root. Passes the public Minecraft (NetherNet) ports, which arrive through that
# network's router, over Tailscale to the MetalLB addresses in the cluster.
#   sudo bash pi-forward.sh install   copy to /usr/local/sbin, start now and at every boot, switch off the old relays
#   sudo bash pi-forward.sh status    show the rules with their counters
#   sudo bash pi-forward.sh uninstall take it all away and switch the old relays on again (they are from the RakNet
#                                     time and do not work with current Minecraft versions)
# Needs the Pi to accept cp-01's subnet route: sudo tailscale set --accept-routes
# Public port                            -> server (always TCP 19132 + UDP 32000-32019 there)
#   TCP 19132, UDP 32000-32019           -> survival   192.168.50.104
#   TCP 19133, UDP 32100-32119           -> creative   192.168.50.113
#   TCP 19134, UDP 32200-32219           -> survival 2 192.168.50.115
# A service and not iptables-persistent, because that would also save (and later restore) Tailscale's own rules.
set -euo pipefail
export PATH=/usr/sbin:/usr/bin:/sbin:/bin

SERVERS=("192.168.50.104 19132 32000" "192.168.50.113 19133 32100" "192.168.50.115 19134 32200")
BIN=/usr/local/sbin/minecraft-forward
UNIT=/etc/systemd/system/minecraft-forward.service
OLD=(minecraft-relay.service minecraft-relay-creative.service)
ipt() { iptables -w 10 "$@"; }

remove() {
  ipt -t nat -D PREROUTING -j MC-PRE 2>/dev/null || true
  ipt -t nat -D POSTROUTING -j MC-POST 2>/dev/null || true
  ipt -D FORWARD -j MC-FWD 2>/dev/null || true
  for c in MC-PRE MC-POST; do ipt -t nat -F $c 2>/dev/null || true; ipt -t nat -X $c 2>/dev/null || true; done
  ipt -F MC-FWD 2>/dev/null || true
  ipt -X MC-FWD 2>/dev/null || true
}

apply() {
  remove
  sysctl -qw net.ipv4.ip_forward=1
  ipt -t nat -N MC-PRE
  ipt -t nat -N MC-POST
  ipt -N MC-FWD
  local s ip tcp udp i
  for s in "${SERVERS[@]}"; do
    read -r ip tcp udp <<<"$s"
    ipt -t nat -A MC-PRE -p tcp --dport "$tcp" -j DNAT --to-destination "$ip:19132"
    # one rule per port, so that the mapping stays 1:1
    for i in $(seq 0 19); do
      ipt -t nat -A MC-PRE -p udp --dport $((udp + i)) -j DNAT --to-destination "$ip:$((32000 + i))"
    done
    # replies must come back through the Pi
    ipt -t nat -A MC-POST -d "$ip" -o tailscale0 -j MASQUERADE
    ipt -A MC-FWD -d "$ip" -o tailscale0 -j ACCEPT
    ipt -A MC-FWD -s "$ip" -i tailscale0 -j ACCEPT
  done
  ipt -t nat -A PREROUTING -j MC-PRE
  ipt -t nat -A POSTROUTING -j MC-POST
  ipt -I FORWARD -j MC-FWD
}

status() {
  ipt -t nat -L MC-PRE -n -v
  ipt -L MC-FWD -n -v
}

install_service() {
  install -o root -g root -m 755 "$0" "$BIN"
  cat >"$UNIT" <<UNITEOF
[Unit]
Description=Minecraft port forwarding to the homelab
Wants=network-online.target
After=network-online.target tailscaled.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=$BIN apply
ExecStop=$BIN remove

[Install]
WantedBy=multi-user.target
UNITEOF
  systemctl daemon-reload
  systemctl enable minecraft-forward.service
  systemctl restart minecraft-forward.service
  systemctl disable --now "${OLD[@]}"
  local s
  for s in "${SERVERS[@]}"; do
    timeout 5 bash -c "</dev/tcp/${s%% *}/19132" 2>/dev/null && echo "${s%% *}: reachable" || echo "${s%% *}: NOT reachable"
  done
  echo "Service: $(systemctl is-active minecraft-forward), at boot: $(systemctl is-enabled minecraft-forward)"
  echo "Done."
}

uninstall_service() {
  systemctl disable --now minecraft-forward.service || true
  remove
  rm -f "$UNIT" "$BIN"
  systemctl daemon-reload
  systemctl enable --now "${OLD[@]}"
  echo "Removed."
}

[ "$(id -u)" = 0 ] || { echo "Run with sudo."; exit 1; }
case "${1:-}" in
  apply) apply ;;
  remove) remove ;;
  status) status ;;
  install) install_service ;;
  uninstall) uninstall_service ;;
  *) echo "Usage: $0 install|status|uninstall"; exit 2 ;;
esac
