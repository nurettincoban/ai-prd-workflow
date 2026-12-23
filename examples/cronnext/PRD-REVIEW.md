# PRD Review

## Assessment

The PRD is small and clear about what the library does. Its weak point is daylight saving: the one hard requirement did not say what "once" means when a time does not exist or happens twice, and one of the two example zones no longer changes its clocks. The behaviour is still unconfirmed (Q-1 to Q-3), so implementation can start but those answers would change it.

## Findings

| ID | Impact | Finding | Outcome |
|---|---|---|---|
| P1 | High | For a daily job at a time that spring-forward removes or fall-back repeats, no run time was defined, so no test could check one. | Cannot ask: Q-1 and Q-2 hold the assumptions. |
| P2 | High | `Europe/Istanbul` has had no daylight saving since 2016. A transition test on current dates there passes while testing nothing. | Constraints section added. |
| P3 | Medium | FR-7 and G-2 used "daily job" without saying what one is, and FR-7 did not say what "not skipped or doubled" is counted over. | FR-7 reworded. |
| P4 | Medium | Jobs that run more than once a day are covered by no requirement during a transition. | Stays open as Q-3; IDEA.md speaks only of daily jobs. |
| P5 | Medium | Nothing required the search to end for a date that never comes, and a short search limit would wrongly reject 29 February. | Q-12 extended. |
| P6 | Medium | No `Temporal` in Node 22, so local time must be mapped back to an instant by the library itself. This is where FR-7 is most likely to break. | Constraints section added. |
| P7 | Low | "Which field is wrong" had no form a program or a test could read, and a wrong field count has no one field. | Q-20 added. |
| P8 | Low | Every requirement is Must, and the export names are not stated. | Q-21 and Q-22 added. |
| P9 | Low | No success metric. | Already Q-17. |

## Recommendations

- **P1, P4**: confirm Q-1 to Q-3 before RFC work on time zones. If a removed time should instead shift by the length of the gap (02:30 runs at 03:30), the expected results in every transition test change. Under Q-3, an hour field such as `*/24` counts as following elapsed time although it fires once a day. FR-7 covers such a job by its own definition and wins: it runs once.
- **P2, P6**: test transitions on named dates in `America/New_York` and `Europe/Berlin`, and map local time to instants in one place.
- **P3**: FR-7 now reads as in PRD.md. This follows from IDEA.md's "daylight saving must not skip or double a daily job".
- **P5**: include `0 0 30 2 *` and `0 0 29 2 *` from 2097 among the tests.
- **P7**: an example of the clarified form: `0 25 * * *` throws an error with `field: "hour"`.

## Not verified

- Behaviour of zones that skip a whole calendar day (`Pacific/Apia`, December 2011) was not examined. FR-7 cannot hold for a date that did not exist there.
- "Traditional cron" behaviour in Q-3 and Q-6 comes from general knowledge of Vixie cron; no source was read in this run.
