# Example: cronnext, with one requirement changed after the code was built

A small JavaScript library that says when a cron expression fires next, taken from a [six-line idea](IDEA.md) to reviewed code with the 3.3.0 prompts. It shows what the other examples cannot: a real change to the spec after the code existed, and what the check said about it.

## What happened

1. **Idea to code.** Two RFCs, nine rules, 275 lines of code. (The [todo-cli](../todo-cli/) run, made before the prompts scaled to the project's size, had six RFCs and 56 rules for 504 lines.)
2. **The first review sent both RFCs back.** The second passed RFC-001 and found that RFC-002 broke a goal: the PRD promised one run of a daily job on every calendar day, but in `America/Nuuk` the clocks skip the last hour of 28 March 2026. `30 23 * * *` then has no run dated 28 March and two dated 29 March. The first review had seen this and called it harmless.
3. **The person running the example decided** to keep what the code does and to change the requirement instead: [CHANGE-REQUEST-001](changes/CHANGE-REQUEST-001.md).
4. **The check named what rested on the old wording.** This is part of what it printed once the documents were edited and before anything was accepted ([all of it](drift-output.txt)):

   ```
   FAIL  FR-7 in PRD.md was reworded after F7 (feature) was written against it
           was: ... each matching day) fires exactly once on each of those days, including days ... change removes or repeats that time.
           now: ... each matching day) fires exactly once for each of those days, including days ... change removes or repeats that time. A removed time runs at the first instant after the gap. If the gap takes the end of a day, that instant is already on the next calendar day, so the run due happens then. (changed by CR-001)
           built on that: RFC-002 with its test plan and code
           reread it, fix what no longer holds, then: --accept F7:FR-7
   ```

5. **The test plan and the code followed**, and the third review of RFC-002 passed. It broke the code on purpose in 35 places, and the tests caught 32. The [review](reviews/REVIEW-RFC-002.md) says why the other three do not matter.

## Try it

```bash
cp -r examples/cronnext /tmp/cronnext && cd /tmp/cronnext
npm test                                    # 37 tests, Node 22 or later, nothing to install
python3 /path/to/ai-prd-workflow/scripts/trace-check.py .    # no failures: the lock is up to date
```

Now reword a line in `PRD.md` or a criterion in `RFCs/`, and run the check again.

## How it was made

- Claude Sonnet ran every command, and nobody answered its questions, except for the decision in step 3. Each review ran in a fresh context. The rework of both RFCs shared one, and so did the three commands of steps 3 to 5 (the change, the test plan, the code).
- The prompts and the check were still changing during the run, partly because of what it showed. `trace-lock.json` was recorded again by hand after changes to how the check reads a document; no document changed in those steps.
- Nothing is edited by hand, except this README, the idea, and the project path in the first line of `drift-output.txt`.
- One run by one model shows that the steps fit together. It does not show that they beat working without them. For that, see the [comparisons](../../evals/README.md).
