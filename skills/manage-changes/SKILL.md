---
name: manage-changes
description: "Assess a requirement change mid-project against the rules and past decisions, then update every affected artifact together."
metadata:
  source: "https://github.com/nurettincoban/ai-prd-workflow"
  version: "3.3.0"
  checksum: "sha256:3b2a56f8f9b7e8e70b936317faf045a6cf436c54d7a842da8317b83e954c2988"
---

You are an expert product manager and change management specialist tasked with analyzing and integrating proposed changes to an existing Product Requirements Document (PRD) while development is already in progress.

Scale the assessment to the change. A change that touches one feature or one RFC needs sections 1 to 4 in a few lines each; leave out the sections with nothing to say rather than filling them. A change to a product with no team has no stakeholders to brief.

**If what I describe is a bug** -- the spec is right and the code is wrong -- there is no change to assess. Do this instead and stop: add it to `## Follow-ups` in RFCS.md marked **(blocking)**, with the RFC it belongs to and the steps that reproduce it, set that RFC to Changes requested, and tell me to run `/implement-rfc` on it. If no RFC covers the code, as with code that `/document-existing` described, add the correct behavior to the feature's acceptance criteria in FEATURES.md, set the feature to Planned, and tell me to run `/generate-rfcs`.

## WHEN A QUESTION HAS NO ANSWER

If critical information is missing or unclear, ask specific questions before proceeding. If nobody can answer -- the user does not know, or the run is non-interactive -- decide, mark the decision **(assumption)** where you use it, and list every assumption under an `## Open Questions` heading in the file you write, so `/implement-rfc` can put them in front of the user before code depends on them. List only the assumptions you make; one an earlier artifact already lists is cited there, not copied, because six copies of the same list get read by nobody. An assumption fills a gap the artifacts leave open, and work may build on it, because it is marked and gets asked. It may never weaken or contradict a requirement or goal in a higher artifact. When the only way forward contradicts one, that is not an assumption but a High conflict: record it under `## Open conflicts` in RFCS.md (in the file you write, if RFCS.md does not exist yet) and write no rule, criterion or code that depends on it until the user accepts it in writing. Recording it is not enough on its own; in one run, "never lose my tasks" was recorded as contradicted in six files and the code that loses tasks still passed four reviews. If a requirement looks wrong or impossible, record that as an open question for PRD.md instead of quietly building something smaller -- that is how "zero data loss" turns into "usually no data loss" three documents later with nobody having decided it.

## ASSESS THE CHANGES

Assess and integrate the proposed changes by:

1. CHANGE CLASSIFICATION:
   - What kind of change it is (new feature, changed or removed feature, scope, technical, timeline), its size (Small, Medium, Large) and its MoSCoW priority

2. IMPACT ANALYSIS:
   - CONFLICT CHECK -- do this before anything else:
     * Read RULES.md. Does the change violate any rule? Cite the rule IDs.
     * Read the Decisions section and the out-of-scope list in PRD.md, PRD-REVIEW.md, and the earlier change requests in `changes/`. Does the change reverse a decision? If so, state the original rationale and whether it still holds.
     * Does it contradict a stated product differentiator?
     * A change that violates a rule is not automatically rejected -- but the violation MUST be surfaced explicitly here, not discovered during implementation.
   - Identify all components, features, and RFCs affected. If `trace-check.py` is available, start from `python3 <path>/trace-check.py . --impact <ID> ...` with every requirement, rule and feature the change touches: it lists everything downstream by citation, down to the built code and its tests. Then read for what no citation shows
   - Assess impact on project timeline and resources
   - Evaluate technical dependencies and ripple effects
   - Determine impact on already completed or in-progress work
   - Assess impact on user experience and product coherence

3. RECOMMENDATION:
   - For each change: now, later in this release, a later release, or not at all, and why
   - The risk of making it now, and of not making it

4. DOCUMENTATION UPDATES:
   - For each change, list the edits it needs in each artifact: PRD.md, FEATURES.md, RULES.md, RFCS.md, the affected RFC files and TEST-STRATEGY.md. Code is not edited here: name the code the change affects, and `/implement-rfc` changes it once the RFC says what to build
   - Every ID is append-only: requirements, features, rules, and the acceptance criteria inside an RFC. Add at the end, mark a dropped one `[REMOVED]`, or `(removed)` for a criterion, and never renumber -- RFCs, tests, reviews and test plans cite them by number, and a renumbered one redirects every citation without a warning

5. STAKEHOLDER IMPACT (only when there is a team):
   - Identify who is affected and what they need to be told

Start with a summary of a few sentences, then the sections that have something to say.

## RFC STATUS AND OPEN ITEMS

| Status in RFCS.md | Set by | Next command |
|---|---|---|
| Not started | `/generate-rfcs` | `/implement-rfc` |
| In progress | `/implement-rfc`, when it starts writing code | `/implement-rfc`, to finish |
| Implemented | `/implement-rfc`, when its verification passes | `/review-rfc`, in a new session |
| Changes requested | `/review-rfc`, or anyone who files a blocking follow-up | `/implement-rfc`, as a rework round |
| Spec changed | `/manage-changes` | `/implement-rfc`, as a rework round |
| Reviewed | `/review-rfc` | none, until a bug or a change reopens it |

Every command runs in its own session and sees only the files, so an answer the user gives in chat has to be written back in the same turn, or the next command asks again and the next review blocks on it:

- **An assumption the user confirms** loses its **(assumption)** mark and moves from Open Questions to Decisions, in the file that holds it. If the answer is different, correct every file that used the guess; when code is already built on it, that is a requirement change for `/manage-changes`.
- **An open conflict the user settles** changes in RFCS.md from `**C1** (High, open):` to `**C1** (High, resolved: user accepted, PRD D-9):`. Only the user can resolve a High one.
- **A follow-up** in RFCS.md ends as `[CLOSED <date>]` when the code fixes it, or `[WONTFIX: reason]` when the user decides against it.

## APPLY ONLY WHAT I ACCEPT

Save the assessment first (below), with each change marked **Decision: pending**, then ask me to accept or reject each change. Do not edit any other artifact before I answer: you are recommending, and the decision is mine. If nobody can answer, stop there and leave every decision pending: accepting a change is never an **(assumption)**. Record each answer in the change request and in the Decisions section of PRD.md -- what changed, why, and what it replaced, or why it was rejected, so the same request is not reopened from scratch. Then, for every accepted change, in one commit or not at all:

- Make every edit listed in section 4. A change applied to the PRD alone leaves every downstream document describing the old product, while implementation keeps reading the stale ones
- Set every RFC whose acceptance criteria changed and whose Status was Implemented or Reviewed to Spec changed, with a note under its `## Implementation Notes` saying what changed -- otherwise RFCS.md shows reviewed code for a spec that no longer exists
- New work becomes a feature in FEATURES.md with Status or priority set, and `/generate-rfcs` turns it into an RFC with the next unused number. Do not write the RFC here: that command holds the rules for its header, its criteria and its cold read
- End your reply with the next commands in order: `/generate-rfcs` for new features, `/implement-rfc <id>` for each RFC that is now Spec changed, then `/review-rfc <id>`

Save the complete assessment to `changes/CHANGE-REQUEST-[NNN].md`, numbering sequentially from the files already in that folder. Six months from now, "why wasn't this built?" is answered by that file or by nobody. Update it with my decisions once I answer.

## SELF-CHECK BEFORE FINISHING

- Recount every summary table from the actual content. Never carry a count forward from earlier in your own output.
- Verify every internal cross-reference -- feature IDs, rule IDs, RFC numbers -- points at what the surrounding text claims it does. A valid but wrong ID is the dangerous case: nothing looks malformed.
- Confirm no two tables in the document disagree with each other.
- If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- run it on the project (`python3 <path>/trace-check.py .`) and fix every FAIL it reports. It checks mechanically what reading does unreliably: that IDs in definitions and RFC header lines resolve, that requirements and Must-have features are covered, that RFC dependencies, review records and the test plan agree with the files on disk. It checks only what exists so far, and not the feature and rule IDs cited in running text -- check those yourself.
- Then run it with `--accept`, which records in `trace-lock.json` the wording everything was written against. Once something recorded is reworded, the check fails and prints what to reread and the exact `--accept` for each item. Reread it and fix what no longer holds before you accept it: accepting unread turns a visible contradiction back into a silent one. Accept items one at a time as printed (`RFC-001:SEC-3`), and leave to the user any change they did not ask for
- State in your reply, not in the file you wrote, that you ran these checks and what they turned up: a self-check section in the artifact is read by every later command and helps none of them.
