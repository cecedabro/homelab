# Two Minecraft servers crash-looped after the planned shutdown (server-udp-ports)

- **Date noticed:** 2026-12-12 (right after starting the cluster again after the move)
- **Status:** Fixed (config), side effect open (see Prevention)
- **Affected:** `minecraft-bedrock-minecraft-bedrock` (survival) and `minecraft-creative-minecraft-bedrock`; `minecraft-survival2` was fine
- **Noticed by:** Claude, checking pods after scaling the apps back up

## Symptom
Both pods in `CrashLoopBackOff`, exit code 2. Log line:
`ERROR server-udp-ports: conflicting UDP IP prefixes '192.168.50.104' and '<public ip>'; only one public IP is supported.`

## Impact
Both worlds were down from the start-up until the fix (a few minutes). Nothing else affected.

## Investigation
- Pods use `VERSION=LATEST`, so the restart downloaded Bedrock **1.26.70.3** (they ran 1.26.66.1 before; the new data dir has `bedrock_server-1.26.70.3` and `backup-pre-1.26.70.3`).
- `/data/server.properties` of both servers had two entries in `server-udp-ports`: the LAN IP and the public IP `<public ip>`. The older version only logged a complaint about this (noted earlier), 1.26.70.3 refuses to start.
- `minecraft-survival2` only has its LAN IP in that setting, which is why it started normally.

## Cause
A Bedrock server update (via `VERSION=LATEST`) made a mixed LAN + public `server-udp-ports` line fatal.

## Fix
Scaled both deployments to 0, edited `/data/server.properties` on the PVCs through a temporary busybox pod (backup `server.properties.bak-20261212` next to it): removed the `,<public ip>:...` part, leaving `192.168.50.104:32000-32019:32000-32019` (survival) and `192.168.50.113:32000-32019:32000-32019` (creative). Scaled back to 1. Config lives on the PVC, not in git.

## Verification
Both pods `1/1 Running`, log shows `Server started.`

## Next time (quick check + fix)
- Check: `kubectl -n minecraft logs deploy/<name> | grep ERROR`.
- Fix: edit `/data/server.properties` so `server-udp-ports` has one IP prefix only; restart the pod.

## Prevention / follow-ups
- The public entry is gone, so players reaching the servers through the internet path (Pi relay, public IP) may not connect. That path was never verified. It was indeed broken, see [2027-01-02](2027-01-02-minecraft-no-players-from-outside.md).
- proposed: stop using `VERSION=LATEST` blindly; clients need the matching version, so this is a trade-off.

## Recurrences
- (none yet)
