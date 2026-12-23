# Review: RFC-002 Time zones and daylight saving

## Round 1 -- 2026-12-23

Reviewed at commit 9bfe38c; the implementation commit is 9f87a90. Node 22.24.0, tzdata 2026e, on a machine whose zone is UTC. Code was broken only in a scratch copy; the project folder was not touched. The predecessor, RFC-001, is at Changes requested for a rule broken in a test, which does not affect the code this RFC builds on.

### Step 0: run it

No build or typecheck step exists. `npm test`, end of the output:

```
# tests 32
# suites 0
# pass 32
# fail 0
# cancelled 0
# skipped 0
# todo 0
```

```
trace-check:
  12 requirements, 7 features, 9 rules, 2 RFCs
  WARN  RFC-002 is implemented but not reviewed -- run /review-rfc 002
  0 failure(s), 1 warning(s)
```

**Broken on purpose** (criterion: what was broken, and what caught it)

| # | Break | Caught by |
|---|---|---|
| 1 | `timeZone` ignored | #1 and eight others |
| 2 | default is the machine's zone | #2 |
| 2 | day of month and day of week read with local `getDate`/`getDay` | **nothing** on this machine (32 pass) |
| 2 | month read with local `getMonth` | **nothing** on this machine (32 pass) |
| 2 | hours or minutes read with local getters | the run hangs (stopped after 100 s) |
| 3 | message does not name `timeZone`; zone not checked when `n` is 0 | #3 |
| 3 | check that `timeZone` is a string removed | **nothing** (32 pass) |
| 4, 12, 13 | removed time skipped; moved by the length of the gap; one second early | #4, #12, #13 and others |
| 6, 7 | later occurrence used; both used; `from` itself returned | #6, #7, #8, #11 and others |
| 9 | no lookback before the clock goes back; first pass only; first instant found is returned | #9 |
| 10 | elapsed-time job given a run for a removed hour | #10 |
| 11 | `*/24` treated as elapsed-time | #11 |
| 5, 6 | every job with more than one hour treated as elapsed-time | **nothing** (32 pass) |
| 9 | only a bare `*` hour treated as elapsed-time, so `*/2` is not | **nothing** (32 pass) |
| 12 | offsets rounded to whole hours | #12 |
| 13 | wrong offsets for past dates in Istanbul | #13 |
| none | years BC read as AD; probe of 12 hours instead of 36 | nothing; no criterion depends on them |

Two more breaks, `>` for `>=` in the stop condition and one second less lookback, also passed, but neither appears able to change a result.

**Independent check**: a separate minute-by-minute scan, written from the RFC's pseudocode (it takes the field values from `parse`, which RFC-001's review covers), was compared with `nextRun` for 26,282 random expressions and starting points around 19 clock changes in 14 zones, including the whole dates removed in `Pacific/Apia` and `Pacific/Kwajalein`, the two-hour change in `Antarctica/Troll` and the 30-minute ones in Lord Howe. No difference, also with `TZ=America/New_York`.

**Used as a caller**: from the installed package, `30 2 * * *` in New York gives one run a day across 8 March 2026. An unknown zone reads `timeZone is not a known time zone: Mars/Base`. 10,000 runs of `* * * * *` in New York take 2.2 s, against 56 ms for 100,000 in UTC.

### 1. RFC adherence

**Verdict**: NEEDS WORK

- Criteria 1, 2 and 4 to 13 are met by the code. Every test planned in TEST-STRATEGY.md exists.
- Criterion 3 is not met for every value that is not a string. `src/zone.js:28` calls `String(timeZone)`, so `{ timeZone: Object.create(null) }` throws `TypeError: Cannot convert object to primitive value` and not a `RangeError` naming `timeZone`.
- `test/zone.test.js:45`: the non-strings tried (`5`, `null`) are also refused by `Intl`, so the test passes without the string check. Without it, `{ timeZone: ['UTC'] }` is accepted.
- `test/zone.test.js:21-41`: the criterion 2 test uses only `30 2 * * *`, so it checks hours and minutes but not the day and month fields.
- `test/zone.test.js`: nothing tests the line between fixed-time and elapsed-time jobs, apart from `*/24`. Correct results that the suite does not protect:

| Expression, zone | Correct | With the break |
|---|---|---|
| `0 1,13 * * *`, New York, 1 November 2026 | 05:00Z, 18:00Z | runs again at 06:00Z |
| `0 2,14 * * *`, New York, 8 March 2026 | 07:00Z, 18:00Z | 07:00Z run is lost |
| `0 */2 * * *`, Berlin, 25 October 2026 | 00:00Z, 01:00Z, 03:00Z | 01:00Z run is lost |

- C1 (Note, open) was followed as recorded.
- **For the user to confirm**: the assumption about removed times late at night has a real case today. `30 23 * * *` in `America/Nuuk` has no run dated 28 March 2026 and two dated 29 March (00:00 and 23:30). FR-7 and G-2 read literally say one per calendar day. The code does what PRD.md Q-1 and this RFC's Open Question assume, that the run counts for the day it was due, so it is not blocking.

**Suggestions**: add the three expressions above as tests; add `['UTC']` and `Object.create(null)` to the criterion 3 test and leave non-string values out of the message; add an expression with day and month fields, such as `0 0 1 6 MON`, to the criterion 2 script.

### 2. Rules compliance

**Verdict**: PASS

- SRC-1 holds: every `Intl.DateTimeFormat` in `src/` names its zone and no local getter is used. TEST-2 holds in `test/zone.test.js`. The other rules hold.

### 3. Security

**Verdict**: PASS

- The zone name goes only to `Intl` and into the error message.

### 4. Performance

**Verdict**: PASS

- `src/index.js:37` builds a new `Intl` formatter for every run in the list, about 0.2 ms each. Unnoticeable for a preview, slow for thousands.

### 5. Maintainability

**Verdict**: PASS

- `src/index.js:19,26`: a zone passed as a string (`nextRun(e, from, 'America/New_York')`) or misspelled (`{ timezone: ... }`) is ignored and gives UTC times without a word. `null` gives a "Cannot destructure" error. No criterion covers this.
- `src/zone.js:7`: the 36-hour probe assumes no two clock changes within three days. That is written only in the Implementation Notes and belongs in a comment.

**Overall verdict**: NEEDS WORK

**Summary**: The daylight saving logic is right: 26,282 comparisons with an independent scan found no difference. Three tests are weaker than the criteria they carry, and one unusual kind of bad `timeZone` gets the wrong error. The fixes are small.

**Blocking Issues**

1. Criterion 3: a `timeZone` that cannot be converted to a string throws a `TypeError` that does not name `timeZone` (`src/zone.js:28`), and the test still passes with the string check removed (`test/zone.test.js:45`).
2. Criterion 2: the test still passes when the day and month fields are read in the machine's zone (`test/zone.test.js:21-41`).
3. Criteria 5, 6 and 9: the tests still pass when jobs at several listed hours are treated as elapsed-time, or `*/2` as fixed-time. The first would double or skip runs on a clock change.

**Improvement Suggestions**

1. Reject options that are not an object, so a zone passed as a plain string is not silently read as UTC. Filed.
2. Build the zone's formatter once per `nextRuns` call. Filed.
3. Put the three-day assumption in a comment beside `PROBE`. Filed.

## Round 2 -- 2026-12-23, commit 0d08b97

Node 22.24.0, tzdata 2026e. Scope: the rework for round 1's three blocking issues, the files changed since 9bfe38c (`src/zone.js`, `test/zone.test.js`, `test/next.test.js` and the documents) and what uses them. Code was broken only in a scratch copy. The predecessor, RFC-001, is Reviewed (round 2).

**Earlier blocking issues**

1. Criterion 3, value with no string form: **fixed** (`src/zone.js:28-30`). `Object.create(null)` gives a `RangeError` naming `timeZone`, and the test now fails without the string check.
2. Criterion 2, day and month fields: **fixed**. Reading the day of month, weekday or month in the machine's zone each fails the criterion 2 test.
3. Criteria 5, 6 and 9, fixed-time against elapsed-time: **fixed**. Both breaks named in round 1 now fail a test.

### Step 0: run it

No build or typecheck step exists. `npm test`: 35 tests, 35 pass, 0 fail.

`trace-check.py --since 9bfe38c`: 0 failures, 0 warnings. The acceptances it lists come from recording `trace-lock.json` again after the checker changed. PRD.md, FEATURES.md and RULES.md are unchanged since 9f87a90 and the RFC files only gained Implementation Notes, so no wording changed and no code had to.

**Broken on purpose** (18 breaks, 18 caught)

| # | Break | Result |
|---|---|---|
| 2 | day of month, weekday or month read in the machine's zone; default zone is the machine's | caught |
| 2 | hour read in the machine's zone | hang (stopped at 20 s), caught |
| 3 | string check removed; `String(timeZone)` back; value put in the message; bad zone unchecked when `n` is 0 | caught |
| 5, 6, 9, 11 | all multi-hour jobs elapsed-time; only bare `*` elapsed-time; `*/24` elapsed-time | caught |
| 4 | removed time skipped | caught |
| 6 | later occurrence used; both used | caught |
| 7 | `from` itself returned | caught |
| 9 | no lookback before the clock goes back | caught |
| 12 | only one offset probe | caught |

**Used as a caller**: the packed package gives the criterion 4 results, and a bad zone names `timeZone`. A search of all 418 zones `Intl` lists, around every clock change of 2026 and 2027, with daily jobs at 00:30 and 23:30, found dates with no run and dates with two (finding 4).

### Dimensions

- RFC adherence: PASS (all 13 criteria are met; the PRD goal they serve is not, finding 4)
- Rules compliance: PASS (SRC-1 and TEST-2 hold)
- Security: PASS (a non-string zone no longer reaches the message)
- Performance: PASS (suggestion 2)
- Maintainability: PASS (suggestions 1 and 3)

**Overall verdict**: NEEDS WORK

**Summary**: The three blocking issues of round 1 are fixed and every break was caught. One thing remains: in two Greenland zones a 23:30 daily job skips one date and runs twice on the next, which G-2 and FR-7 rule out. Only the user can settle it.

**Blocking Issues**

4. G-2 and FR-7 do not hold where a gap crosses midnight (`src/zone.js`, `gapEnd` and its use in `nextInZone`; C2 in RFCS.md). `30 23 * * *` in `America/Nuuk` runs `2026-03-28T01:30:00Z` (local 27 March 23:30), then `2026-03-29T01:00:00Z` (local 29 March 00:00) and `2026-03-30T00:30:00Z` (local 29 March 23:30): nothing on 28 March, two runs on 29 March. The same happens in 2027, under the name `America/Godthab`, and in `America/Scoresbysund`. The code follows PRD.md Q-1 and criterion 4 exactly. Round 1 reported this as not blocking because an **(assumption)** covers it; that was wrong, since a guess that breaks a PRD goal is blocking. Fix: a decision, not a code change yet. Either accept it (the 00:00 run counts for 28 March, and PRD.md says so), after which C2 is marked resolved; or require a run on the local date it was due, which changes Q-1 and criterion 4 and goes through `/manage-changes`.

**Improvement Suggestions** (all still open under `## Follow-ups`)

1. `src/index.js:19,26`: a zone passed as a plain string or a misspelled option is silently read as UTC (`nextRun('0 9 * * *', from, 'America/New_York')` gives 09:00Z). Filed in round 1. It is the one most worth fixing, as a caller gets a wrong time with no error.
2. Build the zone's formatter once per `nextRuns` call. Filed.
3. Put the three-day assumption in a comment beside `PROBE`. Filed.

## Round 3 -- 2026-12-23, commit 7c881f3

Node 22.24.0, tzdata 2026e. Scope: what reopened the RFC (CR-001: criterion 4 reworded, criterion 14 added), the files changed since 0d08b97 (`src/index.js`, `src/zone.js`, `test/zone.test.js` and the documents) and what uses them, including RFC-001's functions in `src/index.js`. Code was broken only in a scratch copy; `git status` was clean before this file and RFCS.md were written.

**Earlier blocking issues**

1 to 3 (round 1): **fixed**, confirmed in round 2. Their tests still pass, and breaking the string check, the default zone or the fixed-time/elapsed-time line still fails them.

4. G-2 and FR-7 where a gap crosses midnight: **fixed**, by the user's decision and not by a source change. C2 is resolved; PRD D-4, G-2, FR-7, F7 and criterion 4 now describe what the code does. `30 23 * * *` in `America/Nuuk` runs at `2026-03-28T01:30Z`, `2026-03-29T01:00Z` and `2026-03-30T00:30Z`, and two tests assert it.

### Step 0: run it

No build or typecheck step exists. `npm test`: 37 tests, 37 pass, 0 fail.

`trace-check.py --since 0d08b97`: 0 failures, 0 warnings. Each acceptance it lists is justified: FR-7, F6 and F7 carry the wording of CR-001 (D-4, D-5); RFC-002#4 has a new Nuuk assertion that the unchanged search code passes.

**Broken on purpose** (35 breaks, 32 caught)

| # | Break | Result |
|---|---|---|
| 14 | options check removed; `null`, arrays or functions let through; `null` or any falsy value read as absent; only strings rejected; wrong error type; message without `timeZone`; unchecked when `n` is 0 | caught |
| 1, 3 | zone ignored; falsy zone read as UTC; bad zone unchecked when `n` is 0; string check removed | caught |
| 2 | default is the machine's zone | caught |
| 4 | removed time skipped, shifted by the gap, one second late, or dropped when the gap ends on the next date | caught |
| 6, 7 | later occurrence used; both used; `from` itself returned | caught |
| 5, 6, 9, 11 | all multi-hour jobs elapsed-time; only bare `*`; `*/24` elapsed-time; no lookback; stops at the first instant found | caught |
| 12 | offsets rounded to whole hours; one offset probe | caught |
| none | `nextRuns` does not advance or returns one too few; `from` unchecked in `nextRun` | caught |
| none | expression checked after `from` | **survived**: no document says which error wins |
| none | one `Intl` formatter per run again | **survived**: speed only, no criterion |
| none | offset read without rounding to the second | **survived**: cannot change a result, the milliseconds cancel |

**Used as a caller**: from the packed package, a zone passed as a plain string and `null` options throw `RangeError: timeZone must be given in an options object, as { timeZone }`. In the source tree an unknown zone and a bad hour name what is wrong, and 10,000 zoned runs of `* * * * *` take 1.5 s. A misspelled key still gives UTC (suggestion 1).

**Recorded deviation**: the G-2 Nuuk test starts its searches up to 23 hours after the gap, not 24. The reason holds: a later start reaches the run of 30 March, which is outside the three runs asserted.

### Dimensions

- RFC adherence: PASS (all 14 criteria are met)
- Rules compliance: PASS (STACK-1, ARCH-1, ARCH-2, SRC-1, SRC-2, SRC-3, SEC-1, TEST-1 and TEST-2 hold)
- Security: PASS (options of the wrong type are rejected without being put into the message)
- Performance: PASS (one formatter per call)
- Maintainability: PASS (suggestion 2)

**Overall verdict**: PASS

**Summary**: CR-001 is implemented as specified and its tests fail when the behavior is broken. The one open goal conflict was settled by the user, and no blocking issue remains.

**Blocking Issues**

None.

**Improvement Suggestions**

1. `src/index.js:13-19` (`zoneOf`): `{ timezone: 'America/New_York' }` or `{ tz: ... }` is accepted and gives UTC times without an error. Rounds 1 and 2 saw the misspelled option and filed it as a suggestion; it stays one here, because ignoring an unknown key is usual for a JavaScript options object, the documented key is `timeZone`, and D-5 asks only for non-objects to be rejected. Rejecting unknown keys would be a change of behavior: decide it through `/manage-changes`, or close it. Filed.
2. `TEST-STRATEGY.md`: the rows for criteria 4, 14 and G-2 still say "proposed" for tests that now exist. For `/test-strategy`, so not filed.
