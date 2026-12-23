# Homelab terminal: device added in Tailscale, but the terminal did not notice

- **Date noticed:** 2026-12-23
- **Status:** Fixed
- **Affected:** first login of `assistant/terminal-0`, container `tailscale`
- **Noticed by:** the owner added the device; Claude saw that the pod was still logged out

## Symptom
The owner opened the login link and the device appeared, but the pod stayed 1/2 ready and `tailscale status` said "Logged out". 5 restarts in 8 minutes.

## Impact
The first login could not succeed unless it was done within a minute. A dead `homelab-terminal` device was left in Tailscale.

## Investigation
Exit code 1 exactly 60 s after each start: `failed to auth tailscale: tailscale up failed: context deadline exceeded`. Every start logs
`Generating a new nodekey` and a new link, so an older link logs in a key that nobody uses any more.

## Cause
`containerboot`, the start program of the Tailscale image, allows 60 s for `tailscale up`. That is meant for auth keys, not for a person.

## Fix
The container first runs `tailscaled` with `tailscale up` without a time limit when it is logged out, and starts `containerboot` after that
(`command` in `apps/projects/assistant/terminal.yaml`). Then the pod was deleted once.

## Verification
The link stayed the same for more than 90 s with 0 restarts. The owner logged in at 14:41 UTC, the pod became 2/2 ready, and the page
answered with a valid certificate. After a restart it was still logged in.

## Next time (quick check + fix)
`kubectl -n assistant logs terminal-0 -c tailscale | grep login.tailscale.com | tail -1` gives the link that works now. Remove the old
`homelab-terminal` device in Tailscale first, or the new one gets another name.

## Prevention / follow-ups
- Done: the same start script also covers a login that expires later.
- Proposed: switch off key expiry for this device.

## Recurrences
- (none)
