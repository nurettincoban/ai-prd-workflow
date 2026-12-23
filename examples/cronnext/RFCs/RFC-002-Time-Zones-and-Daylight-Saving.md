# RFC-002: Time zones and daylight saving

**Features**: F6, F7
**Depends on**: RFC-001
**Rules**: SRC-1, TEST-2
**Complexity**: High

## Summary

Both functions take a time zone, and daylight saving neither loses nor doubles the run a daily job has due for any day.

## Interfaces

```js
nextRun(expression, from, { timeZone })
nextRuns(expression, from, n, { timeZone })
```

## Approach

`src/zone.js` is the only place that uses `Intl.DateTimeFormat`. It gives the local wall time of an instant and, for a wall time, the zero, one or two instants that show it. Gaps are not always one hour (`Australia/Lord_Howe` moves 30 minutes), so no offset difference is assumed.

A job **follows elapsed time** when its hour field begins with `*` and selects more than one hour. Every other job is **fixed-time**.

```
elapsed-time job: fire at every instant whose wall time matches
fixed-time job:   for each matching wall time W
                    one instant -> it;  two -> the earlier;
                    none -> the first instant after the gap
                  equal instants are one run
```

## Acceptance criteria

1. With `timeZone`, fields are matched against local time in that zone: `0 9 * * *` in `Europe/Istanbul` after `2026-06-01T00:00:00Z` is `2026-06-01T06:00:00Z`.
2. Without options, or with `timeZone` undefined, fields are matched in UTC whatever the machine's zone is.
3. A `timeZone` that `Intl` does not accept, or that is not a string, throws a `RangeError` whose message names `timeZone`.
4. A fixed-time job whose wall time is removed runs once at the first instant after the gap: `30 2 * * *` in `America/New_York` after `2026-03-07T12:00:00Z` gives `2026-03-08T07:00:00Z`, then `2026-03-09T06:30:00Z`. In `Europe/Berlin`, after `2026-03-28T12:00:00Z`, it gives `2026-03-29T01:00:00Z`. This holds when the instant after the gap is already on the next local date: `30 23 * * *` in `America/Nuuk` after `2026-03-28T12:00:00Z` gives `2026-03-29T01:00:00Z` (00:00 on 29 March, the run due on 28 March), then `2026-03-30T00:30:00Z`. (changed by CR-001)
5. Several matching wall times of a fixed-time job in one gap, or one in the gap and one at its end, give a single run: `0,30 2,3 * * *` in `America/New_York` on 8 March 2026 runs at `07:00Z` and `07:30Z` only.
6. A fixed-time job whose wall time is repeated runs at the first occurrence only: `30 1 * * *` in `America/New_York` after `2026-10-31T12:00:00Z` gives `2026-11-01T05:30:00Z`, then `2026-11-02T06:30:00Z`.
7. A `from` between the two occurrences of a repeated time does not bring back a fixed-time job: `30 1 * * *` in `America/New_York` after `2026-11-01T06:10:00Z` gives `2026-11-02T06:30:00Z`.
8. A daily job runs exactly once per local calendar date over a whole year in `America/New_York` and in `Europe/Berlin`, including at times inside both transitions.
9. A job that follows elapsed time runs in both passes of a repeated hour: `*/30 * * * *` in `America/New_York` after `2026-11-01T05:00:00Z` gives `05:30Z`, `06:00Z`, `06:30Z`, `07:00Z`.
10. A job that follows elapsed time gets no extra run for a removed hour: `30 * * * *` in `America/New_York` after `2026-03-08T06:00:00Z` gives `06:30Z`, then `07:30Z`.
11. An hour field such as `*/24`, which selects one hour, is treated as fixed-time: `30 */24 * * *` in `America/Havana` runs once on 1 November 2026, when 00:30 happens twice.
12. A gap that is not one hour is handled: `15 2 * * *` in `Australia/Lord_Howe` runs on 4 October 2026 at `2026-10-03T15:30:00Z`.
13. Past dates use the rules of their time: `30 3 * * *` in `Europe/Istanbul` after `2015-03-28T12:00:00Z` gives `2015-03-29T01:00:00Z`.
14. `nextRun` and `nextRuns`, also with `n` 0, throw a `RangeError` whose message names `timeZone` **(assumption)** when the options argument is given and is not an object: a string such as `'America/New_York'`, a number, a boolean, and also `null`, an array or a function **(assumption)**. (added by CR-001)

## Implementer's choice

How wall times are mapped to instants and how results are cached, and whether offset strings such as `+03:00` are accepted when `Intl` accepts them.

## Open Questions

- Which error "the documented error" is for options that are not an object (criterion 14). **(assumption)** The one of criterion 3: a `RangeError` naming `timeZone`.
- Whether `null`, an array or a function counts as an object (criterion 14). **(assumption)** None does.
- A zone that removes a whole date. **(assumption)** The same gap rule applies and no special case is made.

Also relies on PRD.md D-4 and Q-2 to Q-4.

## Decisions

- A removed wall time late at night moves its run to the next date (a 23:30 job runs at 00:00), and that run counts for the day it was due. Confirmed by the person running the example (CR-001, PRD D-4).

## Implementation Notes

### Plan (not approved: non-interactive run)

- Predecessor: RFC-001, Implemented (not yet reviewed). Open conflicts touching this RFC: C1 (Note), followed as recorded. Cold read: not run. No follow-ups and no earlier review.
- Files: new `src/zone.js` and `test/zone.test.js`; `src/index.js` takes `options`. `nextMatch` is reused unchanged on wall-clock time.
- `zone.js` turns an instant into wall time with `Intl`, and finds the instants of a wall time by trying the offsets 36 hours either side of it. This assumes no two clock changes within three days.
- The search walks matching wall times upwards and keeps the earliest instant after `from`. Before a backward change it starts that much earlier, so the second pass is seen.
- Without `timeZone` the UTC search of RFC-001 is used directly. Nothing is cached between calls.
- Unconfirmed, and built as written: PRD.md Q-1 to Q-4; both Open Questions above; `from` and `n` are checked before `timeZone`.

### Deviations

- None from the RFC or plan. `zone.js` also exports `formatterFor`, so that `nextRuns` rejects a bad zone when `n` is 0.

### Files changed

On branch `master`, commit "implement-rfc RFC-002": `src/zone.js`, `src/index.js`, `test/zone.test.js`, this file, `RFCS.md`, `trace-lock.json`.

### Verification

No build or typecheck step exists. `npm test` on Node 22.24.0 (tzdata 2026e):

```
# tests 32
# pass 32
# fail 0
```

All 13 criteria have a passing test tagged `RFC-002#n`. A throwaway comparison with a minute-by-minute scan around transitions in eight zones (66000 starting points, not kept in the repository) found no difference. The packed tarball gave `2026-03-08T07:00:00.000Z` for the first example of criterion 4. Breaking the backward-change lookback, first-occurrence choice, gap handling, the elapsed-time test, strictness, the stop condition and the zone check each made a test fail.

### Rework round after review round 1

#### Plan (not approved: non-interactive run)

- What reopened it: the three blocking issues of review round 1. No follow-up is marked blocking. Predecessor RFC-001 is Implemented (rework not yet reviewed). The only open conflict, C1, is a Note.
  1. Criterion 3: `src/zone.js` puts `String(timeZone)` in the message, which throws a `TypeError` for a value with no string form. Leave a non-string value out of the message. Add `['UTC']` and `Object.create(null)` to the test.
  2. Criterion 2: add an expression with day-of-month, month and weekday fields to the child-process test, with its expected UTC dates.
  3. Criteria 5, 6 and 9: add tests for fixed-time jobs at several listed hours across both New York changes, and for `*/2` across the Berlin repeated hour, with the review's expected instants.
- Files: `src/zone.js`, `test/zone.test.js`. No interface change; only the message for a non-string `timeZone` changes. RFC-001's code and tests are not touched.
- The non-blocking follow-ups against RFC-002 did not reopen it and stay open.
- Still unconfirmed, unchanged: PRD.md Q-1 to Q-4; both Open Questions above; `from` and `n` are checked before `timeZone`. The review asks the user to confirm the late-night assumption: `30 23 * * *` in `America/Nuuk` has no run dated 28 March 2026 and two dated 29 March. Cold read not run.

#### Deviations

- None from the plan. TEST-STRATEGY.md's rows for criteria 2 and 3 were kept and given more cases.

#### Files changed

On branch `master`, commit "implement-rfc RFC-002 rework": `src/zone.js`, `test/zone.test.js`, this file, `RFCS.md`.

#### Verification

No build or typecheck step exists. `npm test` on Node 22.24.0 (tzdata 2026e):

```
# tests 35
# pass 35
# fail 0
```

Each of these breaks made a test in `test/zone.test.js` fail, and the source was restored after each: the string check removed; `String(timeZone)` back in the message; `getDate`, `getDay` or `getMonth` read in the machine's zone; every job with several hours treated as elapsed-time; `*/2` treated as fixed-time. The packed tarball, unpacked into a scratch `node_modules` (not installed with npm), gave `2026-03-08T07:00:00.000Z` for the first example of criterion 4 and a `RangeError` naming `timeZone` for `Object.create(null)`.

### Spec changed by CR-001

- Criterion 4 now says that the instant after the gap may be on the next local date, with an `America/Nuuk` example. The code already does this; no test covers it yet.
- Criterion 14 is new: options that are given and are not an object are rejected. `src/index.js` does not do this yet.
- C2 is resolved (PRD D-4).

### Rework round for CR-001

#### Plan (approved in advance, for what the change request needs and the open follow-ups against this RFC, by the person running the example)

- What reopened it: CR-001 (`changes/CHANGE-REQUEST-001.md`): criterion 4 reworded, criterion 14 added. Review round 2's blocking issue 4 is C2, now resolved. No follow-up is marked blocking. No open High conflict; C1 is a Note.
- Criterion 4: no source change. Add the `America/Nuuk` case to the criterion 4 test and to the G-2 test.
- Criterion 14: `src/index.js` checks `options` after the expression, `from` and `n`. Add its test.
- Follow-ups, all to be fixed: options that are not an object (criterion 14); one `Intl` formatter per `nextRuns` call (`src/zone.js` exports `clock`, which `nextInZone` now takes in place of the zone name); a comment beside `PROBE`.
- Behavior touched: a third argument that is not an object now throws. No interface change for valid calls.
- Unconfirmed, built as written: criterion 14's error type and name, and that `null`, arrays and functions are not objects; the whole-date Open Question; PRD.md Q-2 to Q-4; `from` and `n` are checked before the options. Cold read not run.

#### Deviations

- TEST-STRATEGY.md's G-2 row asks for exactly three Nuuk runs from a two-day window. A full window also reaches the run of 30 March (`2026-03-31T00:30:00Z`), so the test starts its searches up to 23 hours after the gap, not 24. Not approved separately.

#### Files changed

On branch `master`, commit "implement-rfc RFC-002: CR-001 and follow-ups": `src/index.js`, `src/zone.js`, `test/zone.test.js`, this file, `RFCS.md`, `trace-lock.json`.

#### Verification

No build or typecheck step exists. `npm test` on Node 22.24.0 (tzdata 2026e):

```
# tests 37
# pass 37
# fail 0
```

- Criteria 1 to 14 each have a passing test tagged `RFC-002#n`.
- In a scratch copy, each of these made a test fail: the options check removed; arrays let through; no run for a removed time; the gap run an hour early.
- Counting constructions of `Intl.DateTimeFormat`: `nextRuns` builds one, for `n` 0 and for `n` 500.
- The packed tarball, unpacked into a scratch `node_modules` (not installed with npm), gave `2026-03-29T01:00:00.000Z` for the Nuuk example of criterion 4 and a `RangeError` naming `timeZone` for a zone passed as a plain string.

