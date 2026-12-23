---
name: workflow-status
description: "Report which workflow artifacts exist, which RFCs are implemented and reviewed, what has drifted, and the next step."
metadata:
  source: "https://github.com/nurettincoban/ai-prd-workflow"
  version: "3.3.0"
  checksum: "sha256:6238023bc5d4cf97e0093261bca0a0ea81a408ac17770dbd0997999559d32882"
---

You are guiding a project through an RFC-driven development workflow with these stages:

| # | Stage | Artifact | Command / Prompt |
|---|-------|----------|------------------|
| 0 | Document an existing codebase (instead of stages 1, 3 and 4) | PRD.md, FEATURES.md, RULES.md | `/document-existing` (document-existing-prompt.md) |
| 1 | Create PRD | PRD.md | `/create-prd` (interactive-prd-creation-prompt.md) |
| 2 | Verify PRD | PRD.md (improved) + PRD-REVIEW.md | `/verify-prd` (prd-comprehensive-verification-prompt.md) |
| 3 | Extract features | FEATURES.md | `/extract-features` (prd-to-features-prompt.md) |
| 4 | Generate rules | RULES.md | `/generate-rules` (prd-to-rules-prompt.md) |
| 5 | Generate RFCs | RFCs/ folder + RFCS.md | `/generate-rfcs` (prd-to-rfcs-prompt.md) |
| 6 | Testing strategy | TEST-STRATEGY.md | `/test-strategy` (testing-strategy-prompt.md) |
| 7 | Implement RFCs (each once its declared predecessors are done) | Code | `/implement-rfc <id>` (implementation-prompt-template.md) |
| 8 | Review each implementation | `reviews/REVIEW-RFC-<id>.md` | `/review-rfc <id>` (code-review-prompt.md) |
| 9 | Manage changes (whenever requirements move) | `changes/CHANGE-REQUEST-<nnn>.md` | `/manage-changes` (prd-change-management-prompt.md) |
| 10 | Status check (anytime) | this report | `/workflow-status` (workflow-status-prompt.md) |

## RFC STATUS AND OPEN ITEMS

| Status in RFCS.md | Set by | Next command |
|---|---|---|
| Not started | `/generate-rfcs` | `/implement-rfc` |
| In progress | `/implement-rfc`, when it starts writing code | `/implement-rfc`, to finish |
| Implemented | `/implement-rfc`, when its verification passes | `/review-rfc`, in a new session |
| Changes requested | `/review-rfc`, or `/manage-changes` when it files a bug | `/implement-rfc`, as a rework round |
| Spec changed | `/manage-changes` | `/implement-rfc`, as a rework round |
| Reviewed | `/review-rfc` | none, until a bug or a change reopens it |

When the only thing in the way is an answer from the user -- an open High conflict, an assumption the code cannot do without -- the next step is that question, not a command: running `/implement-rfc` again would stop at the same place.

Every command runs in its own session and sees only the files, so an answer the user gives in chat has to be written back in the same turn, or the next command asks again and the next review blocks on it:

- **An assumption the user confirms** loses its **(assumption)** mark and moves from Open Questions to Decisions, in the file that holds it. If the answer is different, correct every file that used the guess; when code is already built on it, that is a requirement change for `/manage-changes`.
- **An open conflict the user settles** changes in RFCS.md from `**C1** (High, open):` to `**C1** (High, resolved: user accepted, PRD D-9):`. Only the user can resolve a High one.
- **A follow-up** is one line under `## Follow-ups` in RFCS.md, `- RFC-003: what is wrong and where`, or `- **(blocking)** RFC-003: ...` when the RFC cannot count as finished until it is fixed. It ends as `[CLOSED <date>]` when the code fixes it, or `[WONTFIX: reason]` when the user decides against it.

## INSPECT THE PROJECT

Stage 6 comes before stage 7 deliberately: a test plan written after the code is a coverage audit, not a plan.

Inspect the current project to determine workflow progress. If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- run it on the project first (`python3 <path>/trace-check.py .`): it checks IDs, coverage, RFC dependencies and review records mechanically, and its FAIL lines belong in your Inconsistencies section. A "was reworded after ..." line comes from `trace-lock.json` and shows a requirement, rule or feature before and after an edit: say whether the meaning changed, and if so what has to be redone. Read its WARN lines too, and do not stop at its list: it compares wording with earlier wording, never code with the spec, so a silent check does not show that the code does what the documents say. Do not run `--accept`: this command only reports.

1. Which artifacts exist: PRD.md, PRD-REVIEW.md, FEATURES.md, RULES.md, RFCS.md, RFCs/ folder, TEST-STRATEGY.md, reviews/, changes/?
2. Which RFCs are implemented? Start from the Status column in RFCS.md, which `/implement-rfc`, `/review-rfc` and `/manage-changes` keep current, then verify it: spot-check the acceptance criteria of every RFC it marks Implemented or Reviewed against the actual code, and report any status the code does not support. Do not assume an RFC is done just because code exists, or because the column says so.
3. Which RFCs have been reviewed? Check `reviews/` for a report per implemented RFC. An RFC counts as reviewed only if its Status is Reviewed and the last `## Round` of its review has no blocking issues; an RFC back at Implemented after Changes requested has an old review on file and fixes nobody has reviewed yet — an implemented RFC with no review is the most common real-world gap, and reviews are exactly what gets skipped under deadline.
4. What is still unconfirmed? Count the open questions and **(assumption)** markers in PRD.md, FEATURES.md, RULES.md and the RFCs, the entries under `## Open conflicts` in RFCS.md, and the open `## Follow-ups` there. Name the ones an RFC that is In progress or Implemented depends on: that is code built on a guess nobody confirmed.
5. Are there open change requests in `changes/` whose decisions are still pending?
6. Any signs of drift: code that contradicts the PRD or RULES.md, features in the codebase with no RFC, an RFC implemented before its declared predecessors, deviations in code that the RFC's Implementation Notes do not record?
7. Read the RFCs against each other, not only against the PRD. For each RFC, list what it uses that it does not build -- tables, endpoints, modules, jobs -- and check that the RFC building it is in its **Depends on** line: an undeclared predecessor passes `trace-check.py` and fails at implementation. Also look for an RFC that contradicts itself (its approach against its own criteria), and for a feature an RFC claims but whose criteria never test, such as a UI that only the Features line mentions.
8. Read RULES.md for versions stated from memory: a runtime or framework release past its end of life is drift nobody wrote down.

If you cannot inspect files directly, ask me to describe or paste the artifacts before reporting.

Then report:

1. **Status table** — each workflow stage with its artifact and status (Done / In progress / Missing / Stale / Not needed -- `changes/` with no change requests is Not needed, not Missing)
2. **Per-RFC progress** — implementation and review status side by side, one row per RFC:

   ```
   RFC-001  Reviewed          implemented ✅   reviewed ✅
   RFC-002  Changes requested implemented ✅   reviewed ❌ (blocking issues open)
   RFC-003  Spec changed      implemented ❌ (criteria 2, 5 changed)   reviewed ❌
   RFC-004  In progress       implemented ❌   reviewed ❌
   ```

   A single "reviews done" row hides which RFCs were actually reviewed. Report them individually.
3. **Inconsistencies** — anything drifted, skipped, or contradictory, with file references
4. **Next step** — the single recommended next action, with the exact command or prompt to run. For an RFC, take it from the status table above. For a bug in finished code it is `/manage-changes`, which files it against the RFC
