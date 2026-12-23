# cronnext: Features

## Overview

A small ESM library for Node 22 that answers when a five-field cron expression fires next, as one `Date` or a list, in a chosen time zone, without skipping or doubling daily jobs when clocks change. Built by one person in a few evenings.

## Summary

| Category | Must | Should | Could | Won't | Total |
|---|---|---|---|---|---|
| Expressions | 3 | 0 | 0 | 0 | 3 |
| Scheduling | 2 | 0 | 0 | 0 | 2 |
| Time zones | 2 | 0 | 0 | 0 | 2 |
| **Total** | **7** | **0** | **0** | **0** | **7** |

Every feature is Must because PRD.md lists every functional requirement as Must (Q-21).

## Expressions

| ID | Feature | Priority | Source | Complexity | Acceptance Criteria |
|---|---|---|---|---|---|
| F1 | Five-field parsing | Must | FR-3, FR-4 | Medium | Exactly five fields are accepted, each with lists, ranges and steps in the forms of Q-9 and Q-10. |
| F2 | Month and weekday names | Must | FR-5 | Low | Names such as `JAN` and `MON` mean the same as their numbers, per Q-8. |
| F3 | Errors that name the field | Must | FR-8 | Low | A bad expression throws, and the error identifies the field as in Q-20. Expressions that can never fire are rejected (Q-12). |

## Scheduling

| ID | Feature | Priority | Source | Complexity | Acceptance Criteria |
|---|---|---|---|---|---|
| F4 | Next run | Must | FR-1 | Medium | `nextRun` returns the first matching `Date` after `from` (Q-5), combining day of month and day of week as in Q-6. It returns for rare dates such as 29 February. |
| F5 | Next n runs | Must | FR-2 | Low | `nextRuns` returns n matching `Date`s in ascending order with none repeated, and an empty list for n = 0. |

## Time zones

| ID | Feature | Priority | Source | Complexity | Acceptance Criteria |
|---|---|---|---|---|---|
| F6 | Evaluation in a named zone | Must | FR-6 | High | Fields are matched against local time in the named zone, UTC without one (Q-4). Built on `Intl`, which has no local-to-instant conversion. An unknown zone throws, and so do options that are given and are not an object (D-5). (changed by CR-001) |
| F7 | Daylight saving safety | Must | FR-7 | High | A daily job runs exactly once for each matching day, also when its time is removed (D-4) or repeated (Q-2). A removed time runs at the first instant after the gap, even when that is the next calendar day. Other jobs follow Q-3. Shown on named transition dates in `America/New_York`, `Europe/Berlin` and, for a gap at midnight, `America/Nuuk`; Istanbul only with 2015 or earlier dates. (changed by CR-001) |

NFR-1, NFR-2, NFR-3, NFR-4: carried by RULES.md

Won't Have: a seconds field; `@daily`-style macros and `L`, `W`, `#`, `?` (Q-11).

## Open Questions

No assumptions beyond those in PRD.md, cited above by their Q numbers.
