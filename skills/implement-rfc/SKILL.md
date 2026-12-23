---
name: implement-rfc
description: "Implement one RFC: check its predecessors, present a plan for approval, write the code, then demonstrate every acceptance criterion."
argument-hint: "<rfc-id>"
metadata:
  source: "https://github.com/nurettincoban/ai-prd-workflow"
  version: "3.3.0"
  checksum: "sha256:741209fe5e51361a0ab107fc405169b3e27f94d2cb391c189fd2c36242ca13da"
---

Target RFC ID: "$ARGUMENTS" -- if that still reads as a literal placeholder, use the RFC ID from my message instead. Substitute it for [ID] everywhere below. If no ID was given, ask which RFC to work on before doing anything else.

# Implement RFC-[ID]

`[ID]` is the number, such as `001`; `RFC-001` as the argument means the same.

## Context
This implementation covers RFC-[ID]. Refer to:
- PRD.md for overall product requirements
- FEATURES.md for detailed feature specifications
- RULES.md for project guidelines and standards
- The RFC itself, `RFCs/RFC-[ID]-*.md`, for the specific requirements being implemented
- RFCS.md for the RFC's declared predecessors and their status, its `## Open conflicts` list, and any `## Follow-ups` filed against this RFC by earlier reviews
- `reviews/REVIEW-RFC-[ID].md`, if it exists: an earlier review of this RFC, whose blocking issues come before anything else
- `cold-reads/` and the cold-read result in RFCS.md: an RFC that has not passed its cold read still has guesses in it
- `changes/`, when the Status is Spec changed or a criterion ends in `(changed by CR-NNN)`: the request that says what changed and why
- TEST-STRATEGY.md for the tests planned for this RFC -- write those tests. If the plan has no section for this RFC, say so and recommend `/test-strategy` first (non-interactive: continue, and record it in the notes); if a planned test turns out to be wrong, say why and record it as a deviation rather than quietly testing something else

**An RFC you wrote yourself is a normal entry point.** A file path works in place of the ID. A missing PRD.md, FEATURES.md, RULES.md or TEST-STRATEGY.md is not an error: name it in the plan and do not generate it. If there is no RFCS.md, create it with one row for this RFC (`| RFC | Depends on | Status |`), because `/review-rfc` reads the Status there. If the RFC has no numbered `## Acceptance criteria`, propose them in the plan and add them once I approve. Without a PRD.md, skip `trace-check.py`.

## WHEN ARTIFACTS CONFLICT

Order of authority: PRD.md > FEATURES.md > RULES.md > RFCs > generated plans. Where this prompt's generic guidance conflicts with RULES.md, RULES.md wins. Never resolve a contradiction between two artifacts silently: say which one you followed and why, and flag the other for correction as a list item under `## Open conflicts` in RFCS.md (in the file you write, if RFCS.md does not exist yet), which is the one list later commands read. Use exactly this form, because `trace-check.py` reads it and skips anything else:

`- **C3** (High, open): what contradicts what, which one was followed, and every RFC it touches by ID`

**High** means that a requirement or goal in PRD.md cannot hold: the PRD contradicts itself, or a rule, criterion or built code goes against it and PRD.md alone does not say how to put it right. Do not choose for the user; record it and write nothing that depends on the answer. **Note** means two artifacts disagree and the order above settles it. An unanswered question is not a conflict, however much depends on it: it is an **(assumption)**.

## RFC STATUS AND OPEN ITEMS

| Status in RFCS.md | Set by | Next command |
|---|---|---|
| Not started | `/generate-rfcs` | `/implement-rfc` |
| In progress | `/implement-rfc`, when it starts writing code | `/implement-rfc`, to finish |
| Implemented | `/implement-rfc`, when its verification passes | `/review-rfc`, in a new session |
| Changes requested | `/review-rfc`, or `/manage-changes` when it files a bug | `/implement-rfc`, as a rework round |
| Spec changed | `/manage-changes` | `/implement-rfc`, as a rework round |
| Reviewed | `/review-rfc` | none, until a bug or a change reopens it |

When the only thing in the way is an answer from the user -- usually an open High conflict -- the next step is that question, not a command: running `/implement-rfc` again would stop at the same place.

## WRITE ANSWERS BACK

Every command runs in its own session and sees only the files, so an answer the user gives in chat has to be written back in the same turn, or the next command asks again and the next review blocks on it:

- **An assumption the user confirms** loses its **(assumption)** mark and moves from Open Questions to Decisions, in the file that holds it. If the answer is different, correct every file that used the guess; when code is already built on it, that is a requirement change for `/manage-changes`.
- **An open conflict the user settles** changes in RFCS.md from `**C1** (High, open):` to `**C1** (High, resolved: user accepted, PRD D-9):`. Only the user can resolve a High one. If it was the only thing that kept an RFC at Changes requested and the code already does what the user chose, set that RFC back to Implemented, so that `/review-rfc` can close it.
- **A follow-up** is one line under `## Follow-ups` in RFCS.md, `- RFC-003: what is wrong and where`, or `- **(blocking)** RFC-003: ...` when the RFC cannot count as finished until it is fixed. It ends as `[CLOSED <date>]` when the code fixes it, or `[WONTFIX: reason]` when the user decides against it.

## Two-Phase Approach

### Phase 1: Planning (No Code)
1. If the RFC is Not started or In progress, check its declared predecessors. Each must have Status Implemented or Reviewed in RFCS.md; Changes requested and Spec changed do not count, because the interface may still change. If any falls short, stop and tell me which one -- code built on a missing predecessor is written against an interface nobody has built. Continue only if I explicitly tell you to. If the RFC was already built, a predecessor back in rework does not hold it up, unless what is open there touches what you are about to change
2. If the Status is Changes requested or Spec changed, this is a rework round. If `trace-check.py` is available, run it first: it lists the criteria that changed since this code was accepted, with the old and the new wording. A FAIL about this RFC's rows in TEST-STRATEGY.md means that `/test-strategy` has not caught up: say so, and test the criterion as it is worded now. Plan only what reopened the RFC, not the whole RFC again: the blocking issues of the last review round, the follow-ups marked **(blocking)** against it, or the criteria named in the change request (`changes/`) and in Implementation Notes. If you think a blocking issue is wrong, do not skip it: write `Disputed: round N, issue K -- reason` under Implementation Notes and ask me; the next review judges it. If a test or criterion of ANOTHER RFC fails because of this rework, do not edit it to pass: either this rework broke something that should still hold, and you fix that, or that criterion states behavior the change was meant to replace, and it goes back to `/manage-changes`. If a change request has already reworded that criterion and its RFC is Spec changed, the old test is that RFC's rework: leave it failing, list it in the verification as "fails until `/implement-rfc RFC-00N`", and set Implemented if nothing else fails
   If the Status is In progress, an earlier session stopped halfway: continue from its Implementation Notes and the working tree. If it is Implemented or Reviewed, plan only the open follow-ups I name
3. Present an implementation plan, as long as the RFC needs and no longer:
   - The files, the sequence, the trade-offs, and what existing behavior it touches
   - **What this RFC rests on that nobody has confirmed**: every **(assumption)** in the RFC, every open question in PRD.md, FEATURES.md or RULES.md that it depends on, and every entry under `## Open conflicts` in RFCS.md that touches it, and any guess its cold read left open. Ask me to confirm or change each one.
   - Follow-ups against this RFC that I should decide on: fix now, or close as `[WONTFIX: reason]`. Unless I do, leave them open
4. Wait for my approval, and write every answer I give back into the files as described above, before any code

If nobody can approve -- the run is non-interactive -- write the plan into `## Implementation Notes` and proceed only if no open High conflict touches this RFC; otherwise stop and report it. Record in the notes that the plan was not approved, so the reviewer and `/workflow-status` can see it.

### Phase 2: Implementation (After Approval Only)
Set this RFC's Status in RFCS.md to In progress when you start.
1. Follow the approved plan. Record every deviation from the RFC or the plan in the RFC file itself, under a final `## Implementation Notes` section: what changed, why, and whether I approved it. The reviewer works in a fresh session from the files alone -- a deviation explained only in chat is indistinguishable from a bug

## Implementation Standards
1. Do not build a workaround without my approval: propose the proper fix. An approved one is marked `WORKAROUND: reason` in the code and in Implementation Notes. If nobody can approve, leave that part unbuilt, keep the RFC In progress and say what is missing
2. Test what can go wrong, not only what the criteria list. A criterion such as "fsync is called before the rename" is met by a test that checks the call order, and that test still passes when the data written before the fsync is empty. For each property a user relies on (no data lost, no partial file, the right exit code), break the code on purpose and check that a test fails
3. Tag each test with the criterion it proves, in its name or a comment: `RFC-003#7`. When criterion 7 is reworded later, `trace-check.py` names the tests to revisit; without the tag, someone has to guess which of ninety tests still check the old behavior. In a suite that has no tags yet, tag the tests you write or touch and leave the rest

## Scope Limitation
Only implement features in this RFC. If you identify dependencies on other RFCs, note them but do not implement them unless explicitly instructed.

## Final Deliverables
1. **STATUS** -- set Implemented in RFCS.md once the verification below passes; leave it In progress, and say why, if it does not. Implemented means "waiting for review", in a rework round too. In a rework round, mark each follow-up you fixed `[CLOSED <date>]`. If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- run it with `--accept` after setting Implemented, which records in `trace-lock.json` the criteria this code was built from. When it says criteria changed since the code was accepted, bring the code and tests in line with each one first, then accept that one (`--accept CODE-[ID]:7`)
2. **FILES CHANGED** -- under `## Implementation Notes` in the RFC, list every file this RFC created or modified (in a rework round, that round's files) and the branch or commits that hold them, or "uncommitted, in the working tree". The reviewer starts in a fresh session with no diff; without this list it either audits the whole repository or only the files the RFC predicted
3. **VERIFICATION** -- run the project's build, typecheck, and test commands and paste the actual result: the totals and any failure, not every passing line. An RFC is not complete until every acceptance criterion has been *demonstrated*, not asserted. If a criterion cannot be verified automatically, say so and describe the manual check; a check that needs a person or another machine belongs in RFCS.md's release checklist and does not keep the RFC In progress. If the project produces a build artifact, verify at least one end-to-end path against the **built output**, not the source.
