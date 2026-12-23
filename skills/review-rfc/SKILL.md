---
name: review-rfc
description: "Review an implemented RFC in a fresh context against its acceptance criteria, RULES.md and the test plan, and save the review to reviews/."
argument-hint: "<rfc-id>"
context: fork
agent: general-purpose
metadata:
  source: "https://github.com/nurettincoban/ai-prd-workflow"
  version: "3.3.0"
  checksum: "sha256:53c45663ca60ebcb904c11fad930aa2370b2d0be3dd9c3d1db1f60a81180522e"
---

Target RFC ID: "$ARGUMENTS" -- if that still reads as a literal placeholder, use the RFC ID from my message instead. Substitute it for [ID] everywhere below. If no ID was given, ask which RFC to work on before doing anything else.

**Fresh eyes first.** If you wrote or edited the code of this RFC in this conversation, stop now. Tell the user to run this review in a new session, ideally on a different model, and do nothing else. A reviewer holding the author's reasoning reads past the same gaps the author did.

Review the implementation of one RFC against its specification and the project's rules, before the code is merged.

## Inputs
- PRD.md for the Product Type section
- RFCS.md for the RFC's declared predecessors, current status and `## Open conflicts`. A conflict that touches this RFC tells you which artifact the code was meant to follow; an open High conflict that touches it and that the user has not accepted in writing is a blocking issue, even when the code follows the RFC exactly. Otherwise the review certifies code that breaks the PRD because the RFC said so
- The RFC being reviewed: `RFCs/RFC-[ID]-*.md`, including its `## Implementation Notes`
- The implementation code: start from the **Files changed** list and commit or branch in the RFC's Implementation Notes, and say so if that list is missing. Read beyond it wherever the change reaches
- RULES.md for project standards
- FEATURES.md for requirement traceability
- TEST-STRATEGY.md for the tests planned for this RFC -- a planned test that does not exist is a finding

## WHEN ARTIFACTS CONFLICT

Order of authority: PRD.md > FEATURES.md > RULES.md > RFCs > generated plans. Where this prompt's generic guidance conflicts with RULES.md, RULES.md wins. Never resolve a contradiction between two artifacts silently: say which one you followed and why, and flag the other for correction as a list item under `## Open conflicts` in RFCS.md (in the file you write, if RFCS.md does not exist yet), which is the one list later commands read. Use exactly this form, because `trace-check.py` reads it and skips anything else:

`- **C3** (High, open): what contradicts what, which one was followed, and every RFC it touches by ID`

**High** means that a requirement or goal in PRD.md cannot hold: the PRD contradicts itself, or a rule, criterion or built code goes against it and PRD.md alone does not say how to put it right. Do not choose for the user; record it and write nothing that depends on the answer. **Note** means two artifacts disagree and the order above settles it. An unanswered question is not a conflict, however much depends on it: it is an **(assumption)**.

## STEP 0: RUN IT

The RFC's Status must be Implemented, or Reviewed: running this command on a Reviewed RFC asks for a new round, for example after a predecessor changed. If nothing in the files says what reopened it, review what changed since the last round in the files it lists, and say so. At any other Status, say so, name the next command from the table below, and stop: there is nothing finished to review.

Review the code as it is now, at the current commit, not the commit the RFC names. In a second or later round, review what reopened the RFC, every file changed since the last round and what uses them, and mark each earlier blocking issue fixed, still open, withdrawn, or settled by a change request. Judge a disputed one again against the definition of blocking below: withdraw it with the reason if it does not fit, and keep it if it does, whatever the notes say. A criterion the user no longer wants met is a change for `/manage-changes`, not a deviation a note can approve; name that as the next step, because another `/implement-rfc` would end in the same argument. Do not start the whole review again, because a reviewer asked to look at everything always finds something new, and the RFC never closes. The exception is something an earlier round saw and filed as a suggestion although it fits the definition of blocking: say so and make it blocking now. A predecessor that is itself at Changes requested does not stop this review: say which of its open items this RFC depends on.

Before assessing anything, run the project's build, typecheck, and test suite. Paste the totals and any failure, not every passing line. A passing suite is not evidence that the criteria are covered; the breaks below are. If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- run it too: a FAIL that this RFC's criteria changed after its code was accepted (`CODE-[ID]`) is a blocking issue: the code was built from a spec that has since changed. A FAIL about this RFC's rows in TEST-STRATEGY.md is not for `/implement-rfc`, which does not write that file; name `/test-strategy` in your reply and go on with the review. Do not `--accept` it yourself to make it pass, and from the second round on run it with `--since <commit of the last round>`: it lists what was accepted in `trace-lock.json` in between, and for each of those check that something justifies it, in the code or in the wording itself. If that round was uncommitted, or git no longer knows its commit, read every file in Files changed instead. A FAIL about another RFC gets one line in your reply, with the command that owns it. If there is no `trace-lock.json`, say so and do not create it here: recorded now, it would take today's wording for what the code was built from. Reading code cannot distinguish "this test asserts the right thing" from "this test passes," so do not judge it by reading: for each criterion, and for each property a user relies on (no data lost, no partial write, the right exit code), break the code on purpose, run the tests, confirm one fails, and undo it. Break it the way a later edit could: delete a check, flip a condition, return early, use the wrong variable. A break nobody would write by accident proves nothing about the tests, and run the tests with a time limit: a break that makes them hang counts as caught. Do this in a scratch copy, or show at the end that `git status` and `git diff` are what they were before you started: a planted bug you forgot ships under your PASS. For a Small product, the properties a user relies on and any criterion whose test you doubt are enough. List what you broke and whether a test caught it.

Then use the product as the user in PRD.md would: run its main commands or screens, read its help and error messages, and check its goals, not only the RFC's criteria. A criterion can pass while the goal it serves fails.

If you cannot execute commands in this environment, say so explicitly and mark every verdict below as unverified rather than assessing by reading alone.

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

## PRODUCT TYPE

Read the `## Product Type` section of PRD.md and apply only the checks that fit that type. Name only the skips you add to the PRD's list. Read the **Size** there too and scale what you write to it: a Small product gets fewer and shorter sections and only the checks whose failure a user would notice, and a section that does not apply at that size is left out, not filled in. If PRD.md has no such section, or the section records no Size, classify the product and its Size yourself (web app · mobile app · library/SDK · CLI · service/API · data pipeline · game; Small, Medium or Large), say that you did, and recommend running `/verify-prd`.

## Review Dimensions

Mark an inapplicable dimension N/A with one line of reasoning. Do not fill it with reassuring findings.

### 1. RFC ADHERENCE
- Read the RFC's `## Implementation Notes` first. A recorded, approved deviation is not a defect, but judge whether its reasoning holds. A deviation that is not recorded there is a finding
- Every acceptance criterion and API contract, and anything built outside the RFC's scope

### 2. RULES COMPLIANCE
Every rule in RULES.md, by ID

### 3. SECURITY
What a hostile user or a careless caller could do with this code: injection, access to somebody else's data, secrets in logs, responses or errors

### 4. PERFORMANCE
What gets slow or unbounded with the data sizes PRD.md expects, such as a query per row or a file read whole

### 5. MAINTAINABILITY
What the next person to change this will trip over: duplicated logic, dead code, a name that says something else

## Output Format

Write each finding once, in one of the two lists at the end, with its file, line and fix. For each review dimension give one line: PASS, NEEDS WORK or N/A, and the numbers of the findings behind it.

Start every round, the first one too, with `## Round N -- <date>, commit <hash, or "uncommitted">`; the next round reviews what changed since that commit. After the dimensions, provide:

- **Overall verdict**: PASS or NEEDS WORK, on a line of its own written `**Overall verdict**: PASS`. NEEDS WORK whenever a blocking issue remains. `trace-check.py` reads the last such line in the review file and fails an RFC marked Reviewed whose last verdict is not PASS
- **Summary**: 2-3 sentence overall assessment
- **Blocking Issues**: an unmet acceptance criterion, a broken rule (in test code only when it can make a test pass or fail wrongly), a PRD goal the code breaks, an open High conflict as above, a test that still passes when the behavior it covers is broken, or a defect a user of the product in PRD.md could hit -- a wrong result, a crash, lost data, an exploitable input -- whether or not a criterion names it. Anything that fits this definition is blocking however small the fix is. A gap filled by a marked **(assumption)** is not blocking, unless the guess breaks a goal in PRD.md: then it is, whatever it is called
- **Improvement Suggestions**: non-blocking findings. File at most three of them under `## Follow-ups` in RFCS.md with this RFC's ID, the ones you would fix yourself; the rest stay in the review. End your reply by asking about each one: fix it (`/implement-rfc [ID]`, or `/manage-changes` when the spec would have to say something new) or close it as WONTFIX. A list that only grows stops being read. A follow-up marked **(blocking)** is a blocking issue until the code fixes it

Save the complete review to `reviews/REVIEW-RFC-[ID].md`. If that file already exists, append this review as a new round instead of overwriting it: the earlier rounds record what was found and fixed, and a re-review is judged against them. Then set the RFC's Status in RFCS.md to Reviewed, or to Changes requested if any blocking issue remains. If you set Reviewed and FEATURES.md has a Status column, set each of this RFC's features to Implemented there once every RFC that lists that feature is Reviewed; a built feature left as Planned gets planned again by the next `/generate-rfcs`. Where such a feature says which part of an older one it replaces, take that part out of the older one.
