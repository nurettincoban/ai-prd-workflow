# cronnext: Test Strategy

Baseline on 2026-12-23, before the rework for CR-001 (Node 22.24.0): `npm test` ran 35 tests, 35 passed, 0 failed, in `test/expression.test.js`, `test/next.test.js` and `test/zone.test.js`. The RFC-001 section was written before any test existed; the RFC-002 section says which tests exist. All tests use `node:test` under RULES.md TEST-1 and TEST-2.

## RFC-001: Expressions and next run in UTC

| Criterion | Test | Level |
|---|---|---|
| 1 | `test/next.test.js`. The stated example; also `from` exactly on a match, and one millisecond before it. | unit |
| 2 | Single value, range, list of both; collect a full cycle of runs and compare the set. | unit |
| 3 | `*/15`, `10-20/5`, `5/20`, `*/90` in minutes; `1/2` in day of week (includes Sunday as 7). | unit |
| 4 | as stated | unit |
| 5 | `0`, `7`, `SUN` and `5-7`. | unit |
| 6 | `0 0 13 * FRI`: both a Friday that is not the 13th and a 13th that is not a Friday appear. | unit |
| 7 | as stated, and `0 0 13 * *` plus `0 0 * * FRI`. | unit |
| 8 | Tabs, doubled spaces, leading and trailing blanks. | unit |
| 9 | `test/expression.test.js`. Table of one or more bad inputs per case and per field, with the expected `field`; `99 99 * * *` reports `minute`. | unit |
| 10 | 4 and 6 fields, `""`, `"   "`, `@daily`, `undefined`, `5`. | unit |
| 11 | as stated, plus `0 0 29 2 *` accepted. | unit |
| 12 | as stated. A search that gives up early fails here. | unit |
| 13 | n = 0, 1 and 5; each element equals `nextRun` of the previous. | unit |
| 14 | `new Date("x")`, a string, `undefined`. | unit |
| 15 | -1, 1.5, `NaN`, `"3"`, `Infinity`. | unit |
| 16 | Compare `from.getTime()` before and after both calls. | immutability |
| G-1 | For a fixed list of mixed expressions, `nextRuns` equals the result of checking every minute of a two-year span with a matcher written in the test. It fails on any missed or extra run. | numeric correctness |
| G-3 | Criterion 9's table breaks one field at a time in an otherwise valid expression. | unit |

The matcher in the G-1 test lists the allowed values of each case by hand, so it does not reuse the parser.

## RFC-002: Time zones and daylight saving

| Criterion | Test | Level | Exists? |
|---|---|---|---|
| 1 | `test/zone.test.js`. as stated | unit | `test/zone.test.js` |
| 2 | Run the same calls in child processes with `TZ` set to `UTC`, `America/New_York` and `Pacific/Chatham`; outputs must be identical. | determinism | `test/zone.test.js` |
| 3 | `"Mars/Base"`, `5`, `""`, `null`. | unit | `test/zone.test.js` |
| 4 | `test/zone.test.js`. as stated. The `America/Nuuk` case fails if the run due on 28 March is dropped or moved back before the gap. | unit | New York and Berlin: `test/zone.test.js`; Nuuk: proposed |
| 5 | as stated | unit | `test/zone.test.js` |
| 6 | as stated | unit | `test/zone.test.js` |
| 7 | as stated, and `from` of `05:10Z` still gives `05:30Z`. | unit | `test/zone.test.js` |
| 8 | For 2026 in both zones, jobs at 00:00, 01:30, 02:30, 03:00 and 23:30: 365 runs, 365 distinct local dates. | numeric correctness | `test/zone.test.js` |
| 9 | as stated | unit | `test/zone.test.js` |
| 10 | as stated | unit | `test/zone.test.js` |
| 11 | From `2026-10-31T12:00:00Z`: `2026-11-01T04:30:00Z`, then `2026-11-02T05:30:00Z`. | unit | `test/zone.test.js` |
| 12 | as stated | unit | `test/zone.test.js` |
| 13 | as stated | unit | `test/zone.test.js` |
| 14 | `test/zone.test.js`. `'America/New_York'`, `''`, `5`, `true`, `null`, `[]` and a function as options, to `nextRun` and to `nextRuns` with n 1 and 0. Fails if a call returns, or throws anything but a `RangeError` naming `timeZone`. | unit | proposed |
| G-2 | `test/zone.test.js`. Across each 2026 transition of New York, Berlin and Lord Howe, and the Nuuk one of 28 March, start from every 10 minutes in a two-day window: the next run of a daily job never goes backwards, and each due day gets one run. In the first three zones the runs fall on consecutive local dates; for `30 23 * * *` in Nuuk they are exactly 27 March 23:30, 29 March 00:00 and 29 March 23:30. This breaks if `from` inside a repeated or removed hour is mishandled. | numeric correctness | New York, Berlin, Lord Howe: `test/zone.test.js`; Nuuk: proposed |

Prerequisite: RFC-001's parser and search. Expected instants depend on the tzdata inside Node; past dates and 2026 rules (including `America/Nuuk`) are fixed in 2026e, and a future law change could alter later ones.

## Manual gaps

None.
