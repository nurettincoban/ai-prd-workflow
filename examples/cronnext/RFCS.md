# cronnext: RFCs

Implement each with `/implement-rfc <id>`, in order.

| RFC | Title | Features | Depends on | Required by | Status | Cold read |
|---|---|---|---|---|---|---|
| RFC-001 | Expressions and next run in UTC | F1, F2, F3, F4, F5 | none | RFC-002 | Reviewed | not run |
| RFC-002 | Time zones and daylight saving | F6, F7 | RFC-001 | none | Reviewed | not run |

PRD-REVIEW.md's High findings are in RFC-002: P1 in criteria 4 to 7, P2 in criteria 4, 6, 8 and 13.

No release checklist: every criterion can be checked by a test on one machine.

## Open conflicts

- **C1** (Note, open): the assumption in PRD.md Q-3 makes every hour field beginning with `*` follow elapsed time, which would run `30 */24 * * *` twice on a repeated date, against FR-7. FR-7 was followed, as PRD-REVIEW.md recommends; touches RFC-002.
- **C2** (High, resolved: the person running the example accepted, PRD D-4): PRD.md G-2 and FR-7 (a daily job fires once on every calendar day) against the assumption in PRD.md Q-1 and RFC-002 criterion 4 (a removed time runs at the first instant after the gap): where the gap crosses midnight, as in `America/Nuuk` on 28 March 2026, `30 23 * * *` has no run that day and two the next. The person running the example chose to keep what Q-1 and the code do, and FR-7 and G-2 were reworded (CR-001); touches RFC-002.

## Follow-ups

- RFC-001: give `npm test` a time limit (`--test-timeout`), since a parser that lets impossible values through hangs the run instead of failing it.
- RFC-001: add `['* * * * *']` to the criterion 10 test; the non-strings tried now would fail the field count anyway.
- RFC-001: say in the comments of `src/index.js` that expression errors carry `field`.
- RFC-002: reject options that are not an object; `nextRun(e, from, 'America/New_York')` now silently gives UTC times. [CLOSED 2026-12-23]
- RFC-002: build the zone's `Intl` formatter once per `nextRuns` call, not once per run. [CLOSED 2026-12-23]
- RFC-002: say in a comment beside `PROBE` in `src/zone.js` that no two clock changes within three days are assumed. [CLOSED 2026-12-23]
- RFC-002: a misspelled option such as `{ timezone }` in `src/index.js` is silently read as UTC; rejecting unknown keys is a change of behavior (`/manage-changes`).
