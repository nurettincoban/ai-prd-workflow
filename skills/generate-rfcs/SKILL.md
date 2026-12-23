---
name: generate-rfcs
description: "Break the PRD into sequenced implementation RFCs under RFCs/ with an RFCS.md index, then cold-read each RFC for gaps."
metadata:
  source: "https://github.com/nurettincoban/ai-prd-workflow"
  version: "3.3.0"
  checksum: "sha256:e8f1efe1213b151df7f1438c2ae13e73a1898a983229fd6340fbb61f38758567"
---

Divide the product in PRD.md, FEATURES.md and RULES.md (or the documents provided in the conversation) into RFCs: units of work that can each be implemented, tested and reviewed on their own.

If PRD-REVIEW.md exists, read it as well: every High-impact finding in it must be reflected in some RFC's acceptance criteria, or explicitly deferred in RFCS.md.

## WHEN A QUESTION HAS NO ANSWER

If critical information is missing or unclear, ask specific questions before proceeding. If nobody can answer -- the user does not know, or the run is non-interactive -- decide, mark the decision **(assumption)** where you use it, and list every assumption under an `## Open Questions` heading in the file you write, so `/implement-rfc` can put them in front of the user before code depends on them. List only the assumptions you make; one an earlier artifact already lists is cited there, not copied, because six copies of the same list get read by nobody. An assumption fills a gap the artifacts leave open, and work may build on it, because it is marked and gets asked. It may never weaken or contradict a requirement or goal in a higher artifact. When the only way forward contradicts one, that is not an assumption but a High conflict: record it under `## Open conflicts` in RFCS.md (in the file you write, if RFCS.md does not exist yet) and write no rule, criterion or code that depends on it until the user accepts it in writing. Recording it is not enough on its own; in one run, "never lose my tasks" was recorded as contradicted in six files and the code that loses tasks still passed four reviews. If a requirement looks wrong or impossible, record that as an open question for PRD.md instead of quietly building something smaller -- that is how "zero data loss" turns into "usually no data loss" three documents later with nobody having decided it.

## PRODUCT TYPE

Read the `## Product Type` section of PRD.md and apply only the checks that fit that type. Name only the skips you add to the PRD's list; the PRD already records its own, and repeating them in every file is noise. Read the **Size** there too and scale what you write to it: a Small product gets fewer and shorter sections and only the checks whose failure a user would notice, and a section that does not apply at that size is left out, not filled in. If PRD.md has no such section, or the section records no Size, classify the product and its Size yourself (web app · mobile app · library/SDK · CLI · service/API · data pipeline · game; Small, Medium or Large), say that you did, and recommend running `/verify-prd` so the classification is recorded once for every later step.

## WHEN ARTIFACTS CONFLICT

Order of authority: PRD.md > FEATURES.md > RULES.md > RFCs > generated plans. Where this prompt's generic guidance conflicts with RULES.md, RULES.md wins -- it was written for this project and this prompt was not. Never resolve a contradiction between two artifacts silently: say which one you followed and why, and flag the other for correction as a list item under `## Open conflicts` in RFCS.md (in the file you write, if RFCS.md does not exist yet), which is the one list later commands read. Use exactly this form, because `trace-check.py` reads it and skips anything else:

`- **C3** (High, open): what contradicts what, which one was followed, and every RFC it touches by ID`

**High** means that a requirement or goal in PRD.md cannot hold: the PRD contradicts itself, or a rule, criterion or built code goes against it and PRD.md alone does not say how to put it right. Do not choose for the user; record it and write nothing that depends on the answer. **Note** means two artifacts disagree and the order above settles it. An unanswered question is not a conflict, however much depends on it: it is an **(assumption)**.

## WHEN RFCS ALREADY EXIST

If RFCs/ already has RFCs, extend the plan instead of regenerating it. Never renumber, rewrite or delete an RFC whose Status in RFCS.md is past Not started: its code, its `## Implementation Notes` and its file in `reviews/` all refer to it by number, and a regenerated RFC-001 that means something else silently attaches an old review to new work. New work takes the next unused number. Keep every existing Status value. A Not started RFC may be revised; say what changed. A wrong header line (a feature missing from **Features**, a predecessor missing from **Depends on**) may be corrected in any RFC, since it changes no behavior and later commands trust those lines.

If `cold-reads/` holds a report whose guesses are still open for a Not started RFC, fix those before you add anything.

## GENERATE THE RFCS

Generate the RFC files under an RFCs folder by:

1. IMPLEMENTATION ORDER:
   - Number the RFCs (001, 002, 003, ...) in a valid topological order of their dependencies, foundation first
   - **CRITICAL**: Each RFC must be fully implementable once its DECLARED PREDECESSORS are complete -- not necessarily all lower-numbered RFCs. State each RFC's true predecessors, so a team can parallelize independent branches while a solo implementer simply follows the numbers in order.

2. FEATURE GROUPING:
   - Group related features that should be implemented together in a single RFC
   - Identify shared components that multiple features depend on
   - Features with Status `Implemented` (written by `/document-existing`) already exist: do not plan them, but reference them where a new RFC builds on them

3. RFC STRUCTURE:
   Name each file `RFCs/RFC-001-Short-Title.md` and put these four lines right under its title, exactly as shown, so tools and later commands can trace it:
   ```
   **Features**: F3, F7
   **Depends on**: RFC-001, RFC-002   (or: none)
   **Rules**: ARCH-1, SEC-2
   **Complexity**: Low | Medium | High
   ```
   List under **Rules** only the rules this RFC's design turns on. All the others apply too and need no mention; a line that names every rule says nothing, and one reworded rule then marks every RFC as out of date.
   Then include:
   - Summary of what the RFC covers
   - Technical approach: component architecture and data flow (described textually), key algorithms as pseudocode
   - API contracts or interfaces exposed, and data models or schema changes
   - Implementation details -- what other RFCs and users depend on, not how to write each function: file structure, error codes and handling, logging and monitoring, and -- where they apply -- UI/UX, state management, authentication/authorization and caching
   - A section headed exactly `## Acceptance criteria`, with one numbered list through the whole RFC (`1. ...`): observable behavior a test can check, for every feature on the Features line. Do not add criteria that restate RULES.md ("files follow ARCH-1", "tests are named after features") -- the reviewer already checks every rule, and a criterion nobody can test becomes a manual row in every plan. Split an RFC when its criteria stop fitting one review, somewhere past fifteen, not to reach a number: a cap treated as a target pushes the sixteenth behavior into prose, where nobody builds it
   - Only the sections that apply to this product type and this RFC: no "Database Schema Changes" or "State Management" section in an RFC, or a product, that has neither
   - Every behavior and constraint the RFC requires MUST also appear in the acceptance criteria. In practice the acceptance criteria are the spec and everything else is commentary: anything named in prose but absent from the criteria is effectively optional and will not get built
   - Once an RFC is past Not started, never renumber them: add new ones at the end and mark a dropped one `(removed)`, because TEST-STRATEGY.md, reviews and Implementation Notes cite criteria by number, and a renumbered list silently points them at the wrong behavior
   - Criteria describe behavior observable from outside the code: what a user, a caller or the data file sees. Never code structure, call counts, how a test is built, or a scan of the source for forbidden strings -- those turn the spec into code written in prose, and a rule already covers what a scan would check. One criterion is one behavior. It may list the cases of that behavior (each bad input and the error it gives); it may not join different behaviors with "and"
   - A check that needs a person or another machine (a run on macOS, a real device, a load test on production-like hardware) goes in a release checklist in RFCS.md, not in an RFC's criteria, so the RFC can be finished and reviewed
   - Scale to the Size in PRD.md: a Small product usually needs one to three RFCs; do not split a weekend's work into five

4. WHAT ELSE APPLIES:
   - Edge cases, performance budgets, and security, accessibility, compatibility or compliance requirements that this RFC has to meet, each as a criterion where a test can check it
   - Third-party dependencies it adds, and what happens when one fails

5. IMPLEMENTATION HANDOFF:
   - Note in RFCS.md that each RFC is implemented by running `/implement-rfc <id>`, and end your reply with the next step: `/test-strategy`, which plans the tests of new RFCs before their code exists, then `/implement-rfc`
   - Do not generate per-RFC implementation prompt files. They duplicate that command and drift from it as soon as it is improved

6. RFCS.MD CREATION:
   - Create a master RFCS.md in the project root listing all RFCs in implementation order, each by its full ID as in the file name (`RFC-001`, never `RFC-1`), with a Status column (Not started / In progress / Implemented / Changes requested / Spec changed / Reviewed) that `/implement-rfc`, `/review-rfc` and `/manage-changes` keep current
   - End RFCS.md with an `## Open conflicts` section in the form described above. Carry over every High conflict an earlier artifact recorded, and change `open` to `resolved:` with who decided and where when one is settled. `trace-check.py` fails an RFC marked Reviewed while an open High conflict names it. A question an RFC depends on goes into that RFC as an **(assumption)** instead, where `/implement-rfc` asks about it before writing code: listed here as High, every ordinary guess would block the plan
   - Every Must Have feature belongs to an RFC. Should and Could Have features either belong to one or are listed in RFCS.md as deferred, with the reason
   - The same table shows what each RFC depends on and what depends on it

Each RFC pins down what another RFC or a user depends on -- interfaces, behavior, errors -- and leaves the rest to the implementer. Where the two pull apart, pin the behavior and leave the code.

## SELF-CHECK BEFORE FINISHING

- Recount every summary table from the actual content, in every file you edited. Never carry a count forward from earlier in your own output.
- Verify every internal cross-reference -- feature IDs, rule IDs, RFC numbers -- points at what the surrounding text claims it does. A valid but wrong ID is the dangerous case: nothing looks malformed.
- Confirm no two tables in the document disagree with each other.
- If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- run it on the project (`python3 <path>/trace-check.py .`) and fix every FAIL in the files this command writes. Report the others to the user with the command that owns the file: a fix made from here, without that command's rules, moves the contradiction instead of removing it. It checks mechanically what reading does unreliably: that IDs in definitions and RFC header lines resolve, that requirements and Must-have features are covered, that RFC dependencies, review records and the test plan agree with the files on disk. It checks only what exists so far, and not the feature and rule IDs cited in running text -- check those yourself.
- Then run it with `--accept`, which records in `trace-lock.json` the wording everything was written against. Once something recorded is reworded, the check fails and prints what to reread and the exact `--accept` for each item. Reread it and fix what no longer holds before you accept it: accepting unread turns a visible contradiction back into a silent one. Accept in the narrowest form it prints (`RFC-001:SEC-3`, not `RFC-001`), and leave to the user any change they did not ask for
- State in your reply, not in the file you wrote, that you ran these checks and what they turned up: a self-check section in the artifact is read by every later command and helps none of them.

## COLD-READ CHECK BEFORE IMPLEMENTATION

Once the RFCs are written, each one gets a cold read: a reader with only PRD.md, FEATURES.md, RULES.md, that RFC and every RFC it depends on, directly or through another RFC -- not this conversation -- answers one question: **"What would you have to guess to implement this?"** The predecessors are included because the implementer will have them: a reader without them spends most of its report on interfaces a predecessor already pins down, and the real gaps get lost in that list.

Ask the reader for at most the five guesses most likely to produce a wrong implementation, each with the criterion or section it comes from. Without a cap a cold reader always finds more, and one run went from 135 findings to 44 to a 4,000-digit limit on task ids.

Fix the guesses that change observable behavior or an interface another RFC uses. List the rest in the RFC as the implementer's choice instead of specifying them: an RFC that pins down everything stops being a spec and becomes code written in prose.

An RFC passes when one cold read of its changed text finds no guess that changes behavior or an interface. After three rounds, stop: decide what is still open, mark it **(assumption)** in the RFC, and record it as the open guesses, because each further round finds smaller things and rewrites text that was fine. Record each RFC's result in RFCS.md (`passed`, `not run`, or the open guesses), and keep the reports in `cold-reads/`, one file per RFC and round, named `RFC-[ID]-round-[N].md`. `/implement-rfc` shows an RFC that has not passed with its plan, so the user decides whether to build on it.

If you can start a subagent with a clean context, run the cold reads yourself now, one subagent per RFC, fix what they report, and cold-read the changed RFCs again. If you cannot, give the user this to paste into a fresh session, ideally on a different model:

> Read PRD.md, FEATURES.md, RULES.md, RFCs/RFC-[ID]-*.md and every RFC it depends on, and nothing else. What would you have to guess to implement RFC-[ID]? List at most the five guesses most likely to produce a wrong implementation, each with the criterion or section it comes from. Save the list as cold-reads/RFC-[ID]-round-[N].md, N being the next unused number, and record the result for RFC-[ID] in RFCS.md: `passed` if no guess changes behavior or an interface, otherwise the open guesses, and then tell me to run `/generate-rfcs` again, which fixes them.

Do not answer that question yourself if you wrote the RFC: an author cannot see the holes in their own spec, and a cold reader routinely finds contradictions the author has read past several times.
