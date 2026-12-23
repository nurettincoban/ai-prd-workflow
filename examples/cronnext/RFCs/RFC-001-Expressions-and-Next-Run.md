# RFC-001: Expressions and next run in UTC

**Features**: F1, F2, F3, F4, F5
**Depends on**: none
**Rules**: ARCH-1, SRC-1, SRC-2
**Complexity**: Medium

## Summary

The package, the expression parser and its errors, and `nextRun` and `nextRuns` with fields read as UTC. RFC-002 adds time zones.

## Interfaces

```js
import { nextRun, nextRuns } from 'cronnext';
nextRun(expression, from)      // -> Date
nextRuns(expression, from, n)  // -> Date[]
```

Errors are `Error` instances. An expression error has `field`: `minute`, `hour`, `dayOfMonth`, `month`, `dayOfWeek` or `expression`.

| Field | Values | Names |
|---|---|---|
| minute | 0-59 | |
| hour | 0-23 | |
| dayOfMonth | 1-31 | |
| month | 1-12 | JAN to DEC |
| dayOfWeek | 0-7 | SUN to SAT (0 to 6) |

## Approach

`src/index.js` holds the exports, `src/parse.js` turns an expression into the set of values of each field plus whether it began with `*`, and `src/next.js` searches. RFC-002 builds on both.

```
parse(expression): split on blanks; five parts, each a comma list of
  (* | value | value-value) with optional /step; then reject dates that cannot exist
next(parsed, after): t = the whole minute after `after`
  walk forward by month, then day, then hour, then minute, skipping what does not match
```

## Acceptance criteria

1. `nextRun` returns, as a `Date` on a whole minute, the first UTC time strictly after `from` that matches all fields, also when `from` is itself a match or has seconds or milliseconds. `nextRun("*/15 9-17 * * 1-5", new Date("2026-03-06T17:45:00Z"))` is `2026-03-09T09:00:00Z`.
2. A field may be `*`, a value, a range `a-b`, or a comma list of values and ranges, and matches exactly the values written.
3. Steps select every s-th value counting from the start: `*/s` over the whole field, `a-b/s` within the range, `a/s` from `a` to the field's maximum. A step larger than the span selects the start only.
4. Month and weekday names in any letter case stand for their numbers, alone, in lists, in ranges and with steps (`jan`, `MON-FRI`, `Mon,WED`, `JAN-DEC/3`).
5. Both `0` and `7` in day of week mean Sunday, also inside ranges (`5-7` is Friday to Sunday).
6. When neither day of month nor day of week begins with `*`, a day matching either one fires.
7. When day of month or day of week begins with `*`, a day must match both (`0 0 */2 * MON` fires only on Mondays with an odd date).
8. Fields may be separated by several spaces or tabs, with blanks before and after ignored.
9. A value out of range, unknown name, name in a numeric field, reversed range (`FRI-MON`, `MON-SUN`), empty list item, step that is not a positive whole number, or other character (`?`, `L`, `W`, `#`) throws an `Error` whose `field` is that field and whose message names it. With several bad fields, the leftmost is reported.
10. An expression with fewer or more than five fields, an empty one, a macro such as `@daily`, or a value that is not a string throws an `Error` with `field` equal to `expression`.
11. An expression that can never fire (`0 0 30 2 *`, `0 0 31 4,6 *`, `0 0 30 2 */2`) throws an `Error` with `field` equal to `dayOfMonth`, whereas `0 0 31 4 MON` is accepted.
12. An expression that fires rarely returns its date: `0 0 29 2 *` after `2097-01-01T00:00:00Z` gives `2104-02-29T00:00:00Z`.
13. `nextRuns` returns the next n fire times after `from` in ascending order, each the `nextRun` of the one before, and `[]` when n is 0.
14. A `from` that is not a valid `Date` throws a `TypeError` whose message names `from`.
15. An `n` that is not a whole number of zero or more throws a `RangeError` whose message names `n`.
16. Neither function changes the `from` passed in.

## Implementer's choice

The search method, error message wording, behaviour when a result would pass the last `Date` JavaScript can hold, and leading zeros such as `05`.

## Open Questions

- Whether a range may end in `SUN`, as in `MON-SUN`. **(assumption)** No: `SUN` is 0, so the range is reversed (follows Q-10).
- What happens when the expression and another argument are both bad. **(assumption)** The expression is checked first.

Also relies on PRD.md Q-5 to Q-14, Q-20 and Q-22.

## Implementation Notes

### Plan (not approved: non-interactive run)

- Predecessors: none. Open conflicts touching this RFC: none. Cold read: not run, so guesses may remain. No follow-ups and no earlier review.
- Files: `package.json`, `src/parse.js`, `src/next.js`, `src/index.js`, `test/expression.test.js`, `test/next.test.js`.
- `parse` returns a `Set` per field and the leading-`*` flags; names and `7` are normalised there. A never-firing date is one where no selected day exists in any selected month while day of month or day of week begins with `*`.
- `next.js` works on a time value read with UTC getters, so RFC-002 can feed it wall-clock time. It skips whole months, days and hours.
- Order: parser and its tests, search and its tests, exports.
- Unconfirmed, and built as written: both Open Questions above; PRD.md Q-5 to Q-14, Q-20 and Q-22; Q-16 (`"private": true`, version 0.1.0); Node 22 maintenance status (RULES.md).

### Deviations

- Added `"files": ["src"]` to `package.json`, so a packed package holds only the library. Not in the RFC or plan; not approved.
- TEST-STRATEGY.md rows were written as planned. Test loops also assert that each run advances, so a broken search fails instead of hanging.

### Files changed

On branch `master`, commit "implement-rfc RFC-001": `package.json`, `src/index.js`, `src/parse.js`, `src/next.js`, `test/expression.test.js`, `test/next.test.js`, this file, `RFCS.md`, `trace-lock.json`.

### Verification

No build or typecheck step exists. `npm test` on Node 22.24.0:

```
# tests 18
# pass 18
# fail 0
```

All 16 criteria have a passing test tagged `RFC-001#n`. The packed tarball, installed into an empty folder, printed `2026-03-09T09:00:00.000Z` for the example in criterion 1. Breaking the search start, single values, the never-fires check, the `n` check and the `nextRuns` chaining each made a test fail.

### Rework round after review round 1

#### Plan (not approved: non-interactive run)

- What reopened it: one blocking issue, TEST-2 broken in the G-1 test of `test/next.test.js` (two instants written with `Date.UTC`). No follow-up is marked blocking. No open High conflict (C1 is a Note and touches RFC-002).
- Change: write the two instants as `Date.parse` of ISO 8601 strings ending in `Z`. No source change, no change to what is tested. Impact: none outside that test.
- The non-blocking follow-ups against RFC-001 did not reopen it and stay open.
- Still unconfirmed, unchanged: both Open Questions above; PRD.md Q-5 to Q-14, Q-16, Q-20 and Q-22; Node 22 maintenance status (RULES.md). Cold read not run.

#### Deviations

- None from the plan.

#### Files changed

On branch `master`, commit "implement-rfc RFC-001 rework": `test/next.test.js`, this file, `RFCS.md`.

#### Verification

No build or typecheck step exists. `npm test` on Node 22.24.0:

```
# tests 32
# pass 32
# fail 0
```

With "either" turned into "both" for the day fields in `src/next.js`, the G-1 test failed; the source was then restored. The packed tarball, unpacked into a scratch `node_modules` (not installed with npm), printed `2026-03-09T09:00:00.000Z` for the example in criterion 1.
