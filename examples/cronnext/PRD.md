# cronnext: Product Requirements Document

Written from IDEA.md in a non-interactive run. Anything IDEA.md does not say is under Open Questions, not above it. The name "cronnext" is the project folder's.

## Overview

A small JavaScript library that takes a cron expression and tells the caller when it fires next, as a single `Date` or as a list of the next n. It handles time zones, so that daylight saving does not skip or double a daily job, and it rejects a bad expression with an error that says which field is wrong.

## Product Type

- **Type**: library/SDK
- **Size**: Small (one person, a few evenings, a side project)
- **Checks that do not apply**:
  - Infrastructure: nothing is deployed or hosted.
  - Scalability: an in-process function call with no load of its own.
  - Regulatory: no user data is collected or stored.
  - Business model: a side project with nothing to sell.
  - Accessibility: no user interface.
  - Responsive design: no user interface.
  - State management: nothing is kept between calls.
  - Auth: no accounts and no protected resources.

## Goals and Objectives

- **G-1**: A caller gets the next fire time, or the next n, for any valid five-field cron expression.
- **G-2**: A daily job in a zone with daylight saving fires once for every day on which it is due, including the transition days. If a clock change removes the end of a day, a run due in the removed time happens at the first instant after the gap, although that is already the next calendar day. (changed by CR-001)
- **G-3**: A caller who passes a bad expression learns from the error which field is wrong.
- **G-4**: The library stays small enough for one person to build in a few evenings: ESM, no dependencies.

## Scope

**Included**: next fire time, list of the next n, five-field expressions with lists, ranges, steps and month and weekday names, time zones, errors that name the field.

**Excluded**: a seconds field, or any expression that does not have five fields. IDEA.md names no other exclusion; see Open Questions for those assumed.

## Target Audience

People who schedule jobs with cron expressions and need to know, from JavaScript on Node, when they will run, including in zones such as Europe/Istanbul and America/New_York. The author is one of them.

## Functional Requirements

Must:

- **FR-1**: `nextRun(expression, from)` returns a `Date` for the next time the expression fires, for example `nextRun("*/15 9-17 * * 1-5", from)`.
- **FR-2**: The library returns a list of the next n fire times of an expression.
- **FR-3**: An expression has exactly five fields (minute, hour, day of month, month, day of week). There is no seconds field.
- **FR-4**: Fields accept lists, ranges and steps.
- **FR-5**: Fields accept names, such as `MON` for a weekday and `JAN` for a month.
- **FR-6**: The caller can have an expression evaluated in a named time zone, such as `Europe/Istanbul` or `America/New_York`.
- **FR-7**: A daily job (one that fires at one set time on each matching day) fires exactly once for each of those days, including days on which a daylight saving change removes or repeats that time. A removed time runs at the first instant after the gap. If the gap takes the end of a day, that instant is already on the next calendar day, so the run due happens then. (changed by CR-001)
- **FR-8**: A bad expression throws an error that says which field is wrong.

## Non-Functional Requirements

- **NFR-1**: The package is ESM.
- **NFR-2**: The package has no dependencies.
- **NFR-3**: The package runs on Node 22.
- **NFR-4**: Tests use Node's own test runner.

## Constraints

Checked on Node 22.24.0 (tzdata 2026e):

- Node 22 has no `Temporal`. With no dependencies, zone rules come from the built-in `Intl.DateTimeFormat`, which turns an instant into local time but not the reverse, and they change with the Node build.
- `Europe/Istanbul` has had no daylight saving since 2016. Tests of FR-7 use `America/New_York` and another zone that still changes its clocks, and Istanbul only with 2015 or earlier dates.

## User Journeys

1. **Next run**: the developer passes an expression and a starting `Date`, and gets back the `Date` of the next run.
2. **Preview a schedule**: the developer asks for the next n runs to check that an expression means what they intended.
3. **Zoned daily job**: the developer evaluates a daily expression in `America/New_York` across a daylight saving change and gets one run for each day.
4. **Typo**: the developer passes a bad expression and reads from the error which field to fix.

## Success Metrics

Not stated. See Q-17.

## Timeline

A few evenings.

## Decisions

No interview took place, so these are the choices IDEA.md states. It gives no alternatives weighed.

- **D-1**: Five fields only, no seconds. Reason: not stated.
- **D-2**: ESM with no dependencies, on Node 22. Reason: not stated.
- **D-3**: Tests use Node's own test runner. Reason: not stated.
- **D-4** (was Q-1; CR-001, settles C2 in RFCS.md): A fixed-time job whose time spring-forward removes runs once, at the first instant that exists after the gap, also when that instant is on the next calendar day. Several matching times in one gap give one run. Decided by the person running the example: keep what the code does. Replaces the promise in G-2 and FR-7 of one run on every calendar day.
- **D-5** (CR-001): `nextRun` and `nextRuns` throw the documented error when the options argument is given and is not an object. Decided by the person running the example: a zone passed as a plain string silently gave UTC times. Replaces no earlier decision.

## Open Questions

Most consequential first.

- **Q-2**: When a fixed-time job falls in the hour that fall-back repeats, which occurrence runs? **(assumption)** The first one only.
- **Q-3**: Do Q-1 and Q-2 apply to jobs that run many times a day, such as `*/15 * * * *`? **(assumption)** No. When the hour field begins with `*`, the job follows elapsed time: it runs in both passes of a repeated hour and nothing is made up for a removed one. Every other expression is a fixed-time job.
- **Q-4**: How is the time zone passed, and what is used without one? **(assumption)** A last argument `{ timeZone: "Area/City" }`; without it, UTC, so results do not depend on the machine.
- **Q-5**: If `from` is itself a fire time, is it returned? **(assumption)** No, results are strictly after `from`.
- **Q-6**: When day of month and day of week are both restricted, must a day match both or either? **(assumption)** Either, as in traditional cron. A field that begins with `*` is not restricted.
- **Q-7**: What is the list function called? **(assumption)** `nextRuns(expression, from, n, options)`, returning an array of `Date` in ascending order.
- **Q-8**: Which names and numbers are accepted? **(assumption)** Three-letter English month and weekday names in any letter case, also in ranges and lists; both `0` and `7` mean Sunday.
- **Q-9**: Which step forms are accepted? **(assumption)** `*/s`, `a-b/s`, and `a/s` meaning from `a` to the field's maximum.
- **Q-10**: May a range wrap around, such as `FRI-MON`? **(assumption)** No, a range that ends before it starts is an error.
- **Q-11**: Are `@daily`-style macros or `L`, `W`, `#`, `?` supported? **(assumption)** No, they are errors.
- **Q-12**: What happens to an expression that can never fire, such as `0 0 30 2 *`? **(assumption)** It throws an error naming the day-of-month field, and the search always ends. A rare but possible one, such as `0 0 29 2 *` (up to eight years between runs), still returns a date.
- **Q-13**: What happens with an invalid `from`, an unknown time zone, or an n that is not a whole number of zero or more? **(assumption)** Each throws an error naming the argument.
- **Q-14**: May the library change the `from` that the caller passes in? **(assumption)** No.
- **Q-15**: Does something like this already exist that should be read or extracted from? **(assumption)** No.
- **Q-16**: Will it be published to npm, under what name, and with what versioning promise? **(assumption)** Not published for now; no semver or deprecation policy yet.
- **Q-17**: How will you know it succeeded? No metric was given.
- **Q-18**: Are TypeScript types needed? **(assumption)** No.
- **Q-19**: How much process do you want? **(assumption)** The least that a Small project needs: a few rules and one to three RFCs.
- **Q-20**: Should code be able to tell which field was wrong without reading the message, and what names the problem when the number of fields is wrong? **(assumption)** The error has a `field` property: `minute`, `hour`, `dayOfMonth`, `month`, `dayOfWeek`, or `expression` when no single field is at fault. The message names it too.
- **Q-21**: All requirements are Must. Could any wait? **(assumption)** No.
- **Q-22**: What is the public surface? **(assumption)** Named exports `nextRun` and `nextRuns` from the package root; everything else is internal.
