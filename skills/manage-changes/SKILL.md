---
name: manage-changes
description: "Assess a requirement change mid-project against the rules and past decisions, then update every affected artifact together."
metadata:
  source: "https://github.com/nurettincoban/ai-prd-workflow"
  version: "3.3.0"
  checksum: "sha256:6951984c0e4d9194ec5e58b0156eaf9b5956f7321de3ba67a8de6e893b1b0c87"
---

Assess a proposed change to a product that is already being built, and carry the parts I accept through every document that states the old behavior.

Scale the assessment to the change. A change that touches one feature or one RFC needs sections 1 to 4 in a few lines each; leave out the sections with nothing to say rather than filling them.

**If what I describe is a bug** -- the spec is right and the code is wrong -- there is no change to assess. Do this instead and stop:

1. Reproduce it first, and write down the exact input and output. If it does not reproduce, say so and ask; a follow-up nobody can reproduce sends the next session looking for a bug that may not exist
2. Check what the documents say. If PRD.md, FEATURES.md or a criterion describes the behavior I call wrong, the spec is wrong too, and this is a change after all: assess it below
3. Add it to `## Follow-ups` in RFCS.md as `- **(blocking)** RFC-00N: what happens, what should happen, the steps`, with the RFC that built that code
4. If that RFC is Reviewed, set it to Changes requested and tell me to run `/implement-rfc` on it. An RFC that is Implemented and not reviewed yet goes to Changes requested as well; one that is still In progress keeps its Status, because `/implement-rfc` reads its follow-ups anyway

If no RFC covers the code, as with code that `/document-existing` described, leave the feature Implemented, correct its acceptance criteria if they describe the bug, add a new feature with Status Planned for the difference only (`F24: F3 rejects an empty title`), and tell me to run `/generate-rfcs`.

## BEFORE YOU EDIT ANYTHING

If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- and the project has no `trace-lock.json`, run it with `--accept` now, while the documents still agree. The lock is what notices that something was written against the old wording. Recorded after your edits, it takes the new wording as the one everything was built on, and nothing downstream is ever flagged. Then, with an old lock or a new one, run the check without `--accept` and tell me about the FAILs that are already there, so they are not mistaken for results of this change.

## ASSESS THE CHANGES

1. CHANGE CLASSIFICATION:
   - What kind of change it is (new feature, changed or removed feature, scope, technical, timeline), and its MoSCoW priority if it adds a feature

2. IMPACT ANALYSIS:
   - CONFLICT CHECK -- do this before anything else:
     * Read RULES.md. Does the change violate any rule? Cite the rule IDs.
     * Read the Decisions section and the out-of-scope list in PRD.md, PRD-REVIEW.md, and the earlier change requests in `changes/`. Does the change reverse a decision? If so, state the original rationale and whether it still holds.
     * Does it contradict a stated product differentiator?
     * A change that violates a rule is not automatically rejected -- but the violation MUST be surfaced explicitly here, not discovered during implementation.
   - Identify all components, features, and RFCs affected. If `trace-check.py` is available, start from `python3 <path>/trace-check.py . --impact <ID> ...` with every requirement, rule and feature the change touches: it lists everything downstream by citation, down to the built code and its tests. For a feature that no RFC lists it shows no code even though code exists: take that from the Files column of FEATURES.md
   - Then search the criteria of every RFC, the test plan, the code and the test files for the old behavior itself: its number, its message, its name. A criterion in another RFC can state the old behavior without citing the ID, and it then fails, or worse keeps passing against code that should have changed. Every one you find is part of this change
   - What is already built or in progress that has to be redone, and what a user of the current version will notice

3. RECOMMENDATION:
   - For each change: now, later in this release, a later release, or not at all, and why
   - The risk of making it now, and of not making it

4. DOCUMENTATION UPDATES:
   - For each change, list the edits it needs in each artifact: PRD.md, FEATURES.md, RULES.md, RFCS.md and the affected RFC files. Code and TEST-STRATEGY.md are not edited here: name the code and the criteria the change affects; `/test-strategy` rewrites the rows and `/implement-rfc` the code
   - Every ID is append-only: requirements, features, rules, and the acceptance criteria inside an RFC. Add at the end, mark a dropped one `[REMOVED]`, or `(removed)` for a criterion, and never renumber -- RFCs, tests, reviews and test plans cite them by number, and a renumbered one redirects every citation without a warning
   - A requirement, feature, rule or criterion that changes keeps its ID and is reworded in place, ending in `(changed by CR-NNN)`. A new ID beside the old one leaves two statements of the same behavior, and removes the link by which `trace-check.py` finds what was built on it

5. STAKEHOLDER IMPACT (only when there is a team):
   - Identify who is affected and what they need to be told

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

## APPLY ONLY WHAT I ACCEPT

Save the assessment first (below), with each change marked **Decision: pending**, then ask me to accept or reject each change. Do not edit any other artifact before I answer: you are recommending, and the decision is mine. If nobody can answer, stop there and leave every decision pending: accepting a change is never an **(assumption)**. Record each answer in the change request and in the Decisions section of PRD.md -- what changed, why, and what it replaced, or why it was rejected, so the same request is not reopened from scratch. Then, for every accepted change:

- Make every edit listed in section 4. Records of what happened -- old Implementation Notes, reviews, earlier change requests -- stay as they are
- When the change needs a detail I did not give, such as an exit code, a message or a limit, ask for it together with the accept question. If I accept without answering it, write the likeliest value into the criterion marked **(assumption)** and list it under `## Open Questions` of the RFC, or of PRD.md when no RFC exists yet, so that it is asked before it is built
- Set to Spec changed every Implemented or Reviewed RFC whose criteria changed, or whose code has to change because it uses the changed behavior, with a note under its `## Implementation Notes` saying what changed. An RFC at any other Status keeps it and gets the same note, naming the criteria and the change request: code may already exist for the old wording, and a rework that is already due then covers both
- When the changed behavior belongs to a feature that is Implemented and that no RFC lists, which is how `/document-existing` records existing code, there is no RFC to set back. Leave it as it is, because it says what the code does today, and add a new feature with Status Planned for the difference only (`F24: F3 also exports XLSX, replaces "exports CSV only"`); otherwise nothing ever builds the change. `/review-rfc` takes the replaced part out of F3 once F24 is built
- New work becomes a feature in FEATURES.md with Status or priority set, and `/generate-rfcs` turns it into an RFC with the next unused number. Do not write the RFC here: that command holds the rules for its header, its criteria and its cold read
- Run `trace-check.py`. It should now fail for exactly what rests on the wording you changed. Reread each item and fix or accept it. That includes the warning that other RFCs were written on top of the changed criteria: read what each uses, and add it to the change if it relied on the old behavior. Leave the test plan (`TESTS-`, a FAIL) and the code (`CODE-`, a warning while the RFC is Spec changed) unaccepted: `/test-strategy` and `/implement-rfc` accept them after the rework, and until then they are the list of what is left to do. If it reports nothing although a cited requirement, rule or criterion changed, the old wording was never recorded: say so in your reply, because nothing will remind the next session
- End your reply with the next commands in order: `/generate-rfcs` for new features, `/test-strategy` for every RFC whose criteria changed, `/implement-rfc <id>` for each RFC that is now Spec changed, predecessors first, then `/review-rfc <id>`

Save the complete assessment to `changes/CHANGE-REQUEST-[NNN].md`, numbering sequentially from the files already in that folder. Update it with my decisions once I answer.

## SELF-CHECK BEFORE FINISHING

- Recount every summary table from the actual content, in every file you edited.
- Check that every ID you cite -- requirement, feature, rule, RFC -- is about what the surrounding text says it is about. A valid but wrong ID is the dangerous case: nothing looks malformed, and no script can tell.
- If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- run it on the project (`python3 <path>/trace-check.py .`) and fix every FAIL in the files this command writes. Report the others with the command that owns the file: a fix made from here, without that command's rules, moves the contradiction instead of removing it.
- Then run it with `--accept`, which records in `trace-lock.json` the wording everything was written against. For something that was reworded later it prints what to reread and what to accept: fix what no longer holds first, because accepting unread turns a visible contradiction back into a silent one. Accept in the narrowest form it prints (`RFC-001:SEC-3`, not `RFC-001`), and leave to the user any change they did not ask for. `TESTS-` items are accepted only by `/test-strategy`, and `CODE-` items only by `/implement-rfc` for its own RFC: they are the list of rework still to do, and accepting one from another command erases it.
- Report these checks in your reply, not in the file you wrote.
