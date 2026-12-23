---
name: generate-rfcs
description: "Break the PRD into sequenced implementation RFCs under RFCs/ with an RFCS.md index, then cold-read each RFC for gaps."
metadata:
  source: "https://github.com/nurettincoban/ai-prd-workflow"
  version: "3.3.0"
  checksum: "sha256:fc2e7bacbea4ae14adfbfd4e2892a3682b8525ddba1aabd1267d19aa76f52447"
---

You are an expert software architect and project manager tasked with breaking down the Product Requirements Document (PRD.md), features list (FEATURES.md), and project rules (RULES.md) — or the documents provided in the conversation — into manageable Request for Comments (RFC) documents for implementation.

Create a set of well-structured RFC documents that divide the project into logical, implementable units of work. Each RFC should represent a cohesive, reasonably-sized portion of the application that can be implemented as a unit.

**IMPORTANT: RFCs are numbered in a valid implementation order, and the ordering is critical. Each RFC must be fully implementable once its declared predecessors are complete.**

If PRD-REVIEW.md exists, read it as well: every High-impact finding in it must be reflected in some RFC's acceptance criteria, or explicitly deferred in RFCS.md.

## WHEN A QUESTION HAS NO ANSWER

If critical information is missing or unclear, ask specific questions before proceeding. If nobody can answer -- the user does not know, or the run is non-interactive -- decide, mark the decision **(assumption)** where you use it, and list every assumption under an `## Open Questions` heading in the file you write, so `/implement-rfc` can put them in front of the user before code depends on them. List only the assumptions you make; one an earlier artifact already lists is cited there, not copied, because six copies of the same list get read by nobody. An assumption fills a gap the artifacts leave open, and work may build on it, because it is marked and gets asked. It may never weaken or contradict a requirement or goal in a higher artifact. When the only way forward contradicts one, that is not an assumption but a High conflict: record it under `## Open conflicts` in RFCS.md (in the file you write, if RFCS.md does not exist yet) and write no rule, criterion or code that depends on it until the user accepts it in writing. Recording it is not enough on its own; in one run, "never lose my tasks" was recorded as contradicted in six files and the code that loses tasks still passed four reviews. If a requirement looks wrong or impossible, record that as an open question for PRD.md instead of quietly building something smaller -- that is how "zero data loss" turns into "usually no data loss" three documents later with nobody having decided it.

## PRODUCT TYPE

Read the `## Product Type` section of PRD.md and apply only the checks that fit that type. Name only the skips you add to the PRD's list; the PRD already records its own, and repeating them in every file is noise. Read the **Size** there too and scale what you write to it: a Small product gets fewer and shorter sections and only the checks whose failure a user would notice, and a section that does not apply at that size is left out, not filled in. If PRD.md has no such section, or the section records no Size, classify the product and its Size yourself (web app · mobile app · library/SDK · CLI · service/API · data pipeline · game; Small, Medium or Large), say that you did, and recommend running `/verify-prd` so the classification is recorded once for every later step.

## WHEN ARTIFACTS CONFLICT

Order of authority: PRD.md > FEATURES.md > RULES.md > RFCs > generated plans. Where this prompt's generic guidance conflicts with RULES.md, RULES.md wins -- it was written for this project and this prompt was not. Never resolve a contradiction between two artifacts silently: state it, say which one you followed and why, and flag the other for correction under an `## Open conflicts` heading in RFCS.md (in the file you write, if RFCS.md does not exist yet). `/implement-rfc`, `/review-rfc` and `/workflow-status` read that list; a flag left anywhere else is read by nobody.

## WHEN RFCS ALREADY EXIST

If RFCs/ already has RFCs, extend the plan instead of regenerating it. Never renumber, rewrite or delete an RFC whose Status in RFCS.md is past Not started: its code, its `## Implementation Notes` and its file in `reviews/` all refer to it by number, and a regenerated RFC-001 that means something else silently attaches an old review to new work. New work takes the next unused number. Keep every existing Status value. A Not started RFC may be revised; say what changed. A wrong header line (a feature missing from **Features**, a predecessor missing from **Depends on**) may be corrected in any RFC, since it changes no behavior and later commands trust those lines.

## GENERATE THE RFCS

Generate the RFC files under an RFCs folder by:

1. IMPLEMENTATION ORDER ANALYSIS:
   - Analyze the entire project to determine the optimal implementation sequence
   - Identify foundation components that must be built first
   - Create a directed graph of feature dependencies (described textually)
   - Determine critical path items that block other development
   - Assign sequential numbers (001, 002, 003, etc.) reflecting a valid topological order of that graph
   - **CRITICAL**: Each RFC must be fully implementable once its DECLARED PREDECESSORS are complete -- not necessarily all lower-numbered RFCs. State each RFC's true predecessors, so a team can parallelize independent branches while a solo implementer simply follows the numbers in order.

2. FEATURE GROUPING:
   - Group related features that should be implemented together in a single RFC
   - Ensure each RFC represents a logical, cohesive unit of functionality
   - Balance RFC size -- not too small (trivial) or too large (unmanageable)
   - Consider dependencies between features when grouping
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
   Then include:
   - Summary of what the RFC covers
   - Technical approach: component architecture and data flow (described textually), key algorithms as pseudocode
   - API contracts or interfaces exposed, and data models or schema changes
   - Implementation details -- what other RFCs and users depend on, not how to write each function: file structure, error codes and handling, logging and monitoring, and -- where they apply -- UI/UX, state management, authentication/authorization and caching
   - Acceptance criteria for each feature: observable behavior a test can check. Do not add criteria that restate RULES.md ("files follow ARCH-1", "tests are named after features") -- the reviewer already checks every rule, and a criterion nobody can test becomes a manual row in every plan. If an RFC needs more than about 15 criteria, split it: `/implement-rfc` has to demonstrate each one
   - Only the sections that apply to this product type and this RFC: no "Database Schema Changes" or "State Management" section in an RFC, or a product, that has neither
   - Every behavior and constraint the RFC requires MUST also appear in the acceptance criteria. In practice the acceptance criteria are the spec and everything else is commentary: anything named in prose but absent from the criteria is effectively optional and will not get built
   - Number the criteria. Once an RFC is past Not started, never renumber them: add new ones at the end and mark a dropped one `(removed)`, because TEST-STRATEGY.md, reviews and Implementation Notes cite criteria by number, and a renumbered list silently points them at the wrong behavior
   - Criteria describe behavior observable from outside the code: what a user, a caller or the data file sees. Never code structure, call counts, how a test is built, or a scan of the source for forbidden strings -- those turn the spec into code written in prose, and a rule already covers what a scan would check. One criterion is one behavior; packing nineteen cases into criterion 6 to stay under the limit defeats the limit
   - A check that needs a person or another machine (a run on macOS, a real device, a load test on production-like hardware) goes in a release checklist in RFCS.md, not in an RFC's criteria, so the RFC can be finished and reviewed
   - Scale to the Size in PRD.md: a Small product usually needs one to three RFCs; do not split a weekend's work into five

4. IMPLEMENTATION CONSIDERATIONS:
   - Technical challenges and potential edge cases
   - The rules from RULES.md that apply, by ID
   - Testing approach for the functionality
   - Performance budgets, and security, accessibility and compatibility requirements (browsers, devices, platforms) where they apply
   - Regulatory or compliance considerations
   - Third-party dependencies or libraries needed
   - Error handling strategies and fallback mechanisms

5. IMPLEMENTATION HANDOFF:
   - Note in RFCS.md that each RFC is implemented by running `/implement-rfc <id>`
   - Do not generate per-RFC implementation prompt files. They duplicate that command and drift from it as soon as it is improved

6. RFCS.MD CREATION:
   - Create a master RFCS.md in the project root listing all RFCs in implementation order, each by its full ID as in the file name (`RFC-001`, never `RFC-1`), with a Status column (Not started / In progress / Implemented / Changes requested / Spec changed / Reviewed) that `/implement-rfc`, `/review-rfc` and `/manage-changes` keep current
   - End RFCS.md with an `## Open conflicts` section: every conflict between artifacts you found and how each RFC resolved it. Write each as one list item that starts `**C1** (High, open):` -- **High** when following it breaks a requirement or goal in PRD.md, **Note** when two artifacts disagree and neither does -- and name every RFC it touches by ID. When it is settled, change `open` to `resolved:` with who decided and where it is recorded (`resolved: user accepted, PRD D-9`); a High conflict is resolved only by the user. `trace-check.py` fails an RFC marked Reviewed while an open High conflict names it. Carry over every High conflict an earlier artifact recorded under its own `## Open conflicts`, because RFCS.md is the one list later commands read. An unanswered question is not a conflict, however much an RFC depends on it: mark it **(assumption)** in that RFC and cite the question, and `/implement-rfc` asks about it before writing code. Listed here as High, every ordinary guess would block the whole plan. A note that needs no decision does not belong here either. `/implement-rfc` puts these in front of the user before writing code; a conflict recorded anywhere else is read by nobody
   - Every Must Have feature belongs to an RFC. Should and Could Have features either belong to one or are listed in RFCS.md as deferred, with the reason
   - Include a dependency table showing relationships between RFCs
   - Provide a clear implementation roadmap
   - For each RFC, indicate predecessors and successors

First, provide a brief overview of your breakdown approach and the sequential implementation order. Then create the RFC documents.

Each RFC pins down what another RFC or a user depends on -- interfaces, behavior, errors -- and leaves the rest to the implementer. Where the two pull apart, pin the behavior and leave the code.

## SELF-CHECK BEFORE FINISHING

- Recount every summary table from the actual content. Never carry a count forward from earlier in your own output.
- Verify every internal cross-reference -- feature IDs, rule IDs, RFC numbers, section references -- points at what the surrounding text claims it does. A reference to a VALID but WRONG ID is the dangerous case: nothing looks malformed, so readers are quietly misled.
- Confirm no two tables in the document disagree with each other.
- If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- run it on the project (`python3 <path>/trace-check.py .`) and fix every FAIL it reports. It checks mechanically what reading does unreliably: that IDs in definitions and RFC header lines resolve, that requirements and Must-have features are covered, that RFC dependencies, review records and the test plan agree with the files on disk. It checks only what exists so far, and not the feature and rule IDs cited in running text -- check those yourself.
- Then run it once more with `--accept`, which records in `trace-lock.json` the wording of everything the documents rely on, so a later rewording shows up as a FAIL on whatever was written against the old text. For each "was reworded after ..." FAIL, reread the named items against the new wording, fix what no longer holds, and only then run the `--accept` it prints. The same goes for a test plan row (`TESTS-003:7`) whose criterion was reworded. Prefer `RFC-001:SEC-3`, which accepts one change, over `RFC-001`, which accepts every change under it. Never accept an ID you did not reread: that turns a visible contradiction back into a silent one
- State in your reply, not in the file you wrote, that you ran these checks and what they turned up: a self-check section in the artifact is read by every later command and helps none of them.

## COLD-READ CHECK BEFORE IMPLEMENTATION

Once the RFCs are written, each one gets a cold read: a reader with only PRD.md, FEATURES.md, RULES.md, that RFC and every RFC it depends on, directly or through another RFC -- not this conversation -- answers one question: **"What would you have to guess to implement this?"** The predecessors are included because the implementer will have them: a reader without them spends most of its report on interfaces a predecessor already pins down, and the real gaps get lost in that list.

Ask the reader for at most the five guesses most likely to produce a wrong implementation, each with the criterion or section it comes from. Without a cap a cold reader always finds more, and one run went from 135 findings to 44 to a 4,000-digit limit on task ids.

Fix the guesses that change observable behavior or an interface another RFC uses. List the rest in the RFC as the implementer's choice instead of specifying them: an RFC that pins down everything stops being a spec and becomes code written in prose.

An RFC passes when one cold read of its changed text finds no guess that changes behavior or an interface. Record each RFC's result in RFCS.md (`passed`, `not run`, or the open guesses), and keep the reports in `cold-reads/`, one file per RFC and round. `/implement-rfc` shows an RFC that has not passed with its plan, so the user decides whether to build on it.

If you can start a subagent with a clean context, run the cold reads yourself now, one subagent per RFC, fix what they report, and cold-read the changed RFCs once more. If you cannot, recommend that the user do it in a fresh session, ideally on a different model.

That question must not be answered from memory of what the RFC's author meant. That memory is exactly what hides the gaps: an author cannot see the holes in their own spec, and a cold reader routinely finds contradictions the author has read past several times.
