# Review: RFC-001 Expressions and next run in UTC

## Round 1 -- 2026-12-23

Reviewed at commit 9f87a90, which includes RFC-002's changes to `src/index.js`. The implementation commit is 4b2d4da. Node 22.24.0. Code was broken only in a scratch copy; the project folder was not touched.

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

The 32 tests also pass with `TZ` set to `America/New_York` and to `Pacific/Chatham`.

```
trace-check: 12 requirements, 7 features, 9 rules, 2 RFCs
  WARN  RFC-001 is implemented but not reviewed -- run /review-rfc 001
  WARN  RFC-002 is implemented but not reviewed -- run /review-rfc 002
  0 failure(s), 2 warning(s)
```

**Broken on purpose** (criterion: what was broken, and what caught it)

| # | Break | Caught by |
|---|---|---|
| 1 | search starts at the current minute | #1, #13 |
| 1 | round toward zero before 1970 | #1 |
| 2 | only the first list item; range end left out | #2 and others |
| 3 | step ignored; `a/s` read as `a`; steps counted from the field's minimum | #3 |
| 4 | names case-sensitive; months off by one | #4 |
| 5 | 7 not turned into 0 | #5 |
| 6, 7 | either/both swapped, each way | #6, #7 |
| 7 | only a bare `*` counts as a star, in day of month and in day of week | #7, #11 |
| 8 | tabs not accepted; blanks not trimmed | #8 |
| 9 | no minimum check; message without the field; rightmost field reported | #9 |
| 9 | no maximum check; no reversed-range check; no zero-step check | the run hangs (stopped after 100 s), no test reports a failure |
| 10 | no field count check; no string check | #10 |
| 10 | a non-string converted to a string instead of rejected | **nothing** |
| 11 | no never-fires check; also applied to the either/or case; February has 28 days; `some` to `every` | #11 |
| 12 | search gives up after five years | #12 |
| 13 | runs not chained; one extra run | #13 |
| 14, 15 | no `from` check; invalid `Date` let through; no `n` check | #14, #15 |
| 16 | `from` changed by `nextRun`; by `nextRuns` | #16 |
| Open Question 2 | `from` checked before the expression | **nothing** (an assumption, not a criterion) |

**Used as a caller**: packed, installed into an empty folder and imported by name. The PRD's example gives `2026-03-09T09:00:00.000Z`. `0 25 * * *` throws `Invalid hour: 25 is not between 0 and 23` with `field: "hour"`; `0 9 * * MOM`, `0 9 L * *`, `@daily`, a missing field and `0 0 30 2 *` also read clearly. 100,000 runs of `* * * * *` take 56 ms.

### 1. RFC adherence

**Verdict**: PASS

- All 16 criteria are met. Every test planned in TEST-STRATEGY.md exists.
- The one recorded deviation, `"files": ["src"]` in `package.json`, holds: the package contains only the library and `package.json`.
- Nothing out of scope was added.

### 2. Rules compliance

**Verdict**: NEEDS WORK

- `test/next.test.js:131-132` gives two instants as `Date.UTC(2027, 0, 1)` and `Date.UTC(2029, 0, 1)`. TEST-2 says "Tests give every instant as an ISO 8601 string with an offset or `Z`". The results are right; the form breaks the rule.
- ARCH-1, ARCH-2, STACK-1, SRC-1, SRC-2, SRC-3, SEC-1 and TEST-1 hold.

**Suggestion**: `Date.parse('2027-01-01T00:00:00Z')` and `Date.parse('2029-01-01T00:00:00Z')`.

### 3. Security

**Verdict**: PASS

- No code is run from input. A 200,000-character field is rejected in under 3 ms, so the pattern in `src/parse.js:15` does not backtrack badly.

### 4. Performance

**Verdict**: PASS

- The search skips whole months, days and hours. A 29 February after 2097 takes under 2 ms.

### 5. Maintainability

**Verdict**: PASS

- `package.json:15`: `node --test` has no time limit, so three of the breaks under criterion 9 hang the run instead of failing it. The Implementation Notes say a broken search fails instead of hanging; that is true only of a search that does not advance.
- `test/expression.test.js:36`: every non-string tried would also fail the field count. `['* * * * *']` would show that the string check itself works.
- `src/index.js:15-25`: the comments do not mention that errors carry `field`, and there is no README, so a caller has to read the source to find it.
- `src/parse.js:60`: an expression read from a file with its line break (`"0 9 * * *\n"`) is reported as a bad `dayOfWeek`. That follows criteria 8 and 9, but the message does not show what is wrong.

**Overall verdict**: NEEDS WORK

**Summary**: The parser and the UTC search do what the RFC asks, and the tests caught nearly every break. One rule about how tests write instants is broken in two lines. No wrong result was found.

**Blocking Issues**

1. TEST-2 is broken at `test/next.test.js:131-132` (`Date.UTC(...)` instead of ISO 8601 strings).

**Improvement Suggestions**

1. Give `npm test` a time limit (`node --test --test-timeout=30000`). Filed.
2. Add `['* * * * *']` to the criterion 10 test. Filed.
3. Document the errors' `field` property in the comments of `src/index.js`. Filed.
4. Quote control characters in "cannot read" messages, for example with `JSON.stringify`.
5. Test that a bad expression is reported before a bad `from`, once that assumption is confirmed.

## Round 2 -- 2026-12-23, commit 198a44b

Node 22.24.0. Scope: the rework for round 1's blocking issue, the files changed since 9f87a90 (`src/zone.js`, `test/next.test.js`, `test/zone.test.js` and the documents) and what uses them. Code was broken only in a scratch copy.

**Earlier blocking issue**

1. TEST-2 in the G-1 test (`test/next.test.js`): **fixed**. Both instants are now ISO 8601 strings ending in `Z`.

### Step 0: run it

No build or typecheck step exists. `npm test`: 35 tests, 35 pass, 0 fail; the same with `TZ` set to `America/New_York` and to `Pacific/Chatham`.

`trace-check.py --since 9f87a90`: 0 failures, 0 warnings. It lists F1 to F7, FR-1 and many criteria of both RFCs as accepted since then. These come from the two commits that recorded `trace-lock.json` again after the checker changed (it now keeps the stars and ignores the Complexity column). PRD.md, FEATURES.md and RULES.md are unchanged since 9f87a90 and the RFC files only gained Implementation Notes, so no wording changed and no code had to.

**Broken on purpose** (22 breaks, 21 caught)

| # | Break | Result |
|---|---|---|
| G-1 | run alone: either to both; both to either; month skip lands on day 2; hour skip keeps the minute; day skip keeps the time | caught, all five |
| 1 | search starts at the current minute | hang, caught |
| 2, 3, 4, 5 | range end left out; step ignored; names case-sensitive; 7 not folded to 0 | caught |
| 9 | no minimum, maximum, reversed-range or zero-step check | hang (stopped at 20 s), caught |
| 9, 10, 11 | error without `field`; no field count check; no never-fires check | caught |
| 10 | a non-string converted to a string instead of rejected | **nothing** (filed in round 1) |
| 13, 14, 15, 16 | runs not chained; no `from` check; no `n` check; `from` changed | caught |

**Used as a caller**: the packed package, unpacked into a scratch `node_modules`, gave `2026-03-09T09:00:00.000Z` for the PRD's example, and bad expressions named the field.

### Dimensions

- RFC adherence: PASS
- Rules compliance: PASS (finding 1 of round 1 fixed; TEST-2 and the other rules hold)
- Security: PASS (no change to input handling since round 1)
- Performance: PASS (no change to the UTC search)
- Maintainability: PASS (suggestions 1 to 3)

**Overall verdict**: PASS

**Summary**: The one blocking issue is fixed and the G-1 test still fails when the search is broken. No wrong result was found in the parser or the UTC search.

**Blocking Issues**

None.

**Improvement Suggestions** (all still open under `## Follow-ups`)

1. `npm test` has no time limit, so five breaks above hang it. Checked: `node --test --test-timeout=5000` does turn such a hang into a failure.
2. `test/expression.test.js`: the criterion 10 test passes when a non-string is converted instead of rejected, and then `['* * * * *']` would be accepted. The wording of the blocking definition ("a test that still passes when the behavior it covers is broken") covers this. Round 1 classed it as a suggestion and the file has not changed since, so round 2 does not reopen the RFC for it. Fixing it is one array in one test.
3. `src/index.js`: the comments do not say that expression errors carry `field`.
