# Homelab terminal: Tailscale would forget its login at every restart

- **Date noticed:** 2026-12-23, a minute after the first start
- **Status:** Fixed
- **Affected:** `assistant/terminal-0`, container `tailscale`; nobody used it yet
- **Noticed by:** Claude, reading the first log

## Symptom
`store.New failed: creating state directory: chmod /var/lib/tailscale: operation not permitted; starting with in-memory store`

## Impact
None yet. After the owner's login, every pod restart would have asked for a new login and made a new device.

## Investigation
No earlier case. `ls -lan /var/lib/tailscale`: owned by 0:1000 with mode 2775; the container runs as 1000:1000.
Writing works through the group, `chmod` does not, because only the owner of a folder may do that.

## Cause
tailscaled does a `chmod` on its state folder. The root of a Longhorn volume belongs to root; `fsGroup` only changes the group.

## Fix
`TS_STATE_DIR` is now `/var/lib/tailscale/state`, a folder that tailscaled makes and owns. Then `kubectl -n assistant delete pod terminal-0`
(the StatefulSet is `OnDelete`).

## Verification
After the restart at 14:28 UTC: no `in-memory store` line, and `/var/lib/tailscale/state/tailscaled.state` exists, owned by 1000. That the
login itself survives a restart can only be checked after the owner has logged in: not checked yet.

## Next time (quick check + fix)
`kubectl -n assistant logs terminal-0 -c tailscale | grep "in-memory store"` must show nothing. For any app that runs as a normal
user and complains about `chmod` on a volume: give it a folder inside the volume.

## Prevention / follow-ups
- Done: comment next to the setting in `terminal.yaml`.

## Recurrences
- (none)
