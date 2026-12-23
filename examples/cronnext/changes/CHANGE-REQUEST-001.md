# CR-001: Daily jobs across a gap at midnight, and options that are not an object

Date: 2026-12-23. Asked for by the person running the example, who accepted both changes in advance and answered open conflict C2 with the request.

Before any edit, `trace-check.py` reported 0 failures and 0 warnings.

## 1. Classification

| Change | What | Kind |
|---|---|---|
| CHG-1 | Keep what the code does where a clock change removes the end of a day: a daily job due then runs at the first instant after the gap, on the next calendar day. FR-7 and G-2 stop promising one run on every calendar day. | Changed requirement (settles C2) |
| CHG-2 | `nextRun` and `nextRuns` throw the documented error when the options argument is given and is not an object. | Changed behavior of F6. Not filed as a bug: no requirement or criterion says what happens today. |

Neither adds a feature.

## 2. Impact

**Conflicts**

- RULES.md: no rule is violated. CHG-2 must throw an `Error` subclass (SRC-2).
- CHG-1 weakens a promise: G-2 and FR-7 said one run on every calendar day. PRD-REVIEW.md P3 reworded FR-7 from the idea's "daylight saving must not skip or double a daily job". Counted per day the job is due, that still holds. Counted by calendar date it does not: `30 23 * * *` in `America/Nuuk` has no run dated 28 March 2026 and two dated 29 March. The sentence about skipping and doubling in the PRD.md Overview is kept and read per due day.
- CHG-1 confirms the assumption in PRD.md Q-1 and RFC-002's Open Question about late-night removed times. It reverses no earlier decision. No earlier change requests exist.
- CHG-2 reverses nothing.

**Affected**: FR-7, G-2, F6, F7, RFC-002 (criteria 4 and new 14). RFC-001 is not affected: none of its criteria mentions options, and its code does not use the changed behavior. RFC-002 criterion 8 says "exactly once per local calendar date" for `America/New_York` and `Europe/Berlin` only, where that stays true, so it is unchanged. The test `G-2 around every transition` uses zones with no gap at midnight and stays valid.

**Built code to redo**: `src/index.js` (CHG-2), tests in `test/zone.test.js` (both), TEST-STRATEGY.md rows for criterion 4, G-2 and new 14. CHG-1 needs no source change.

**What a user notices**: CHG-1, nothing. CHG-2, a call such as `nextRun(e, from, 'America/New_York')` or with `null` options now fails with the documented error instead of giving UTC times or an unrelated `TypeError`.

## 3. Recommendation

- CHG-1: now. It costs documents and one test case. Not making it leaves C2 open and RFC-002 blocked.
- CHG-2: now. The risk is that a caller who passes a wrong third argument starts getting an error. Not making it leaves silently wrong times.

## 4. Edits

| File | CHG-1 | CHG-2 |
|---|---|---|
| PRD.md | Reword G-2 and FR-7; move Q-1 to Decisions as D-4 | Add D-5 |
| FEATURES.md | Reword F7 | Reword F6 |
| RULES.md | none | none |
| RFCS.md | C2 resolved; RFC-002 Status | RFC-002 Status |
| RFCs/RFC-002 | Summary, criterion 4, Decisions, Open Questions, note | Criterion 14, Open Questions, note |
| TEST-STRATEGY.md (`/test-strategy`) | Rows for criterion 4 and G-2 | Row for criterion 14 |
| Code (`/implement-rfc`) | Test only | `src/index.js` and test |

## Details not given

"The documented error" names no error for options. **(assumption)** It is criterion 3's: a `RangeError` whose message names `timeZone`. **(assumption)** `null`, arrays and functions count as not an object; `undefined` counts as not given.

## Decisions

- CHG-1: **Decision: accepted** by the person running the example (in the request, ahead of this assessment). PRD D-4.
- CHG-2: **Decision: accepted** by the person running the example (in the request, ahead of this assessment). The two details above were not answered and stay assumptions. PRD D-5.
