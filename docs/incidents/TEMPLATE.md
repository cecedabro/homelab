# <Short title: what the user saw>

- **Date noticed:** YYYY-MM-DD (time if it matters)
- **Status:** Open | Mitigated | Fixed | Cause unknown
- **Affected:** which apps / nodes / users
- **Noticed by:** who or what (user report, alert, Claude check)

## Symptom
What was seen, in the user's words and in measurable terms (error text, "0 B/s", HTTP codes).

## Impact
Who could not do what, and for how long.

## Investigation
What was checked, in order, with the command or log line and the result. Include what was ruled out
and how (e.g. "VPN account: tunnel passes a 100 MB download at full speed, so not expired").

## Cause
Root cause, or "unknown" plus the best hypothesis and why it is only a hypothesis.

## Fix
Exactly what was done (commands, commits, manifest changes). Anything that changed the cluster is
also in `docs/changes/changes-YYYY-MM.md` with undo steps.

## Verification
How we know it is fixed (the same check that showed the problem, now passing).

## Next time (quick check + fix)
The 3-5 line version: how to recognise it, the command that confirms it, the command that fixes it.

## Prevention / follow-ups
Alert, probe, config change or doc that would stop or catch it earlier. Mark each: done / proposed / rejected.

## Recurrences
- (date) one line each time it happens again, with anything new learned.
