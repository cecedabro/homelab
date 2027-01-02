# Minecraft: nobody outside the home network could join

- **Date noticed:** 2027-01-02 (Cédric: "glitched for quite some time now"); broken since 2026-12-12 at the latest
- **Status:** Mitigated (all three servers answer from the internet; a real join from outside is still to be tested)
- **Affected:** survival and creative for players outside the home network. Survival 2 had no way in from outside before this fix
- **Noticed by:** Cédric

## Symptom
Friends could not join. On the home network all three servers worked.

## Impact
No play from outside, from 2026-12-12 at the latest until 2027-01-02.

## Investigation
- From home, the known public address of the relay's network: no answer at all on TCP 19132 and 19133.
- `tailscale status --json` showed the Pi behind another public address. On that one, 19132 and 19133 gave "connection refused" at once
  while other ports timed out, so the router's forwards still reached the Pi.
- On the Pi (read-only): up since 2026-12-28, route to the servers fine, all three reachable on TCP 19132, but no `/etc/iptables`,
  no `netfilter-persistent` and no service that sets the forwarding rules. The live rules were not listed (needs the sudo password).
- `/data/server.properties`: both servers advertised only their LAN address.

## Cause
Three things at once:
1. Since the fix of [2026-12-12](2026-12-12-minecraft-udp-ports-crashloop.md) the servers advertised only `192.168.50.x`.
2. The public address of the relay's network changed (date unknown).
3. The Pi restarted on 2026-12-28 and its forwarding rules had never been saved. Inferred from the refused ports and the missing files.

## Fix
- New `apps/projects/minecraft/pi-forward.sh`: a systemd service `minecraft-forward` sets the rules at every boot. Cédric ran `install`.
  It also switched off the two old RakNet relays and already has rules for survival 2 (TCP 19134, UDP 32200-32219).
- Survival and creative: `server-public-ip=<public ip>` plus `server-udp-ports` without an address, pods restarted, nobody was online.
- Survival 2 opened too, the same day: two forwards added in the modem (TCP 19134, UDP 32200-32219) and the same kind of setting.
  The router there is a Ziggo SmartWifi modem, not the Fritz!Box of the older docs.
- Change rows: [2027-01-02-4, -5 and -6](../changes/changes-2027-01.md).

## Verification
`curl http://<public ip>:19132/` and `:19133/` give the server's own 404, five out of five; later `:19134/` too, three out of three. The UDP part is only proven by a player who joins.

## Next time (quick check + fix)
- `curl -m 5 http://<public ip>:19132/`: 404 = good. Refused = rules on the Pi (`sudo /usr/local/sbin/minecraft-forward status`).
  Timeout = other public address or the router's forwards.
- Address changed: put the new one in `server-public-ip` in `/data/server.properties` of each public server and delete its pod.
- Joining starts but then fails: the advertised address or the UDP forwards are wrong.

## Prevention / follow-ups
- Rules survive a restart of the Pi: done (the restart itself is not tested).
- Follow a changing public address automatically, for the players and for `server-public-ip`: proposed.
- Probe on the public ports: proposed.
- Survival 2 from outside: done.
- Allow-list: Cédric does not want it for now (2027-01-02), so anyone with an Xbox account who finds the address can join.

## Recurrences
- (none yet)
