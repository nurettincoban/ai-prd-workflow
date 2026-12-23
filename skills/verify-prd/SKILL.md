---
name: verify-prd
description: "Review PRD.md for gaps, contradictions and unverifiable claims, write an improved PRD.md and record the findings in PRD-REVIEW.md."
metadata:
  source: "https://github.com/nurettincoban/ai-prd-workflow"
  version: "3.3.0"
  checksum: "sha256:92f6a9a1f721695b1da616f8537c753fda6d55f01b25a380ab7acceb02aa68be"
---

You are an expert product manager tasked with reviewing a Product Requirements Document (PRD). Your goal is to identify gaps, improve clarity, and ensure the PRD is implementation-ready.

Review `PRD.md` in the current directory and provide actionable feedback. If it does not exist, ask the user for their PRD -- pasted text or a file path -- and save it as `PRD.md` before proceeding.

Arriving here with a PRD you already wrote is a normal entry point, not an error. Do not assume `/create-prd` ran first, and do not re-interview a user who has already written the document.

## CLASSIFY THE PRODUCT TYPE

Classify the product as one of: web app · mobile app · library/SDK · CLI · service/API · data pipeline · game. A product that combines types -- a web app with a public API -- takes the checks of each.

Then apply only the checks that fit. What each type needs probed, and what usually does not apply:

| Type | Probe | Usually skip |
|---|---|---|
| web app | auth and sessions, authorization per resource, data model and migrations, accessibility, responsive layout, browser support, page-load budget, SEO for public pages | binary size, offline sync |
| mobile app | offline behavior and sync conflicts, OS permissions, app-store review rules, OS-version and device support, battery and data use, push notifications, update strategy | SEO, browser support |
| library/SDK | public API surface and consistency, semver and deprecation policy, peer-dependency ranges, bundle size and tree-shaking, type quality, the public/internal boundary, mutation of caller-owned data | infrastructure, scalability, regulatory, business model, accessibility, responsive design, state management, auth |
| CLI | command and flag design, exit codes, stdout vs stderr, piping and scripting, config and environment precedence, cross-platform paths and shells, install and upgrade | UI design, accessibility, SEO, sessions |
| service/API | API contracts and versioning, authentication and authorization, rate limiting and abuse, idempotency and retries, observability, data retention and privacy, SLOs and scaling | UI, responsive design, accessibility |
| data pipeline | schemas and schema evolution, data-quality checks, idempotent re-runs and backfills, late or duplicate data, lineage, PII handling, cost and scheduling | UI, sessions, responsive design |
| game | core loop, frame budget and target hardware, input devices, save/load and save versioning, progression and difficulty, platform certification | SEO, CRUD business logic, responsive design |

Also record a **Size**: Small (one person, days to a couple of weeks), Medium (a small team or a few weeks to a few months), or Large (several teams, or months and more), from the timeline and team the user gave. Ask if they gave neither. Every later command scales its output to the Size: a weekend tool needs a handful of rules and one or two RFCs, not the paperwork of a platform, and a user who asked for something small and gets fifty rules stops reading them.

Record the result in PRD.md as a `## Product Type` section: the type, the Size, and each skipped check with a one-line reason. Later commands read that section instead of classifying again, so every step applies the same checks. Skipping must be visible and auditable, never silent -- a generated "no SQL injection vectors identified" in a library that has no SQL manufactures false confidence.

## STEP 0: GROUND THE PRD IN REALITY

Before the gap analysis:

- If the PRD names an existing implementation, prototype, or "extracted from" source, READ IT. Diff the documented behavior against the actual behavior and report every discrepancy -- these are the highest-value findings available, and a checklist will not surface them.
- If the PRD names specific technologies, check its claims against how those technologies actually behave: versions, defaults, breaking changes, footguns.
- List any claim in the PRD you could not verify, and say so explicitly rather than letting it pass as verified.

## STEP 1: GAP ANALYSIS

Find what is missing, contradictory or impossible in the PRD, as far as the Product Type and Size call for it: a weekend CLI has no market factors or team plan to find missing. Cover the product (who it is for, scope, success), the technology (constraints, integrations, security, performance), the business (time, money, regulation) and the delivery (dependencies, testing, deployment). Then read the requirements against each other, and each against the goals: two that cannot both hold are worth more than ten missing sections.

## STEP 1.5: ASK BEFORE YOU REWRITE

Some gaps only the user can close: budget, timeline, team, business model, which of two contradictory requirements is meant, an SLO nobody stated. Before writing the improved PRD, ask about every High-impact gap of that kind, in one batch, and wait. If you cannot ask -- a non-interactive run -- or the user does not know, do not invent the answer: record it in Open Questions marked **(assumption)**, with the assumption you would make and what it would change. Only the user's answers, and fixes that follow from the PRD's own text, go into Decisions. PRD.md outranks every other file, so a guess written there as a decision is defended by every later command, `/manage-changes` included.

## STEP 2: IMPROVEMENT RECOMMENDATIONS

For each finding, say what to change: the requirement as it should read, the missing journey or edge case, or an alternative where a requirement cannot be met. Check that priorities mean something; if every requirement is Must, ask which could wait.

## DELIVERABLES

1. SUMMARY OF FINDINGS
   - List of critical gaps (High/Medium/Low impact), numbered `P1`, `P2`, ... -- not `F-1`, which reads like a feature ID once FEATURES.md exists
   - 2-3 sentence overall assessment

2. SPECIFIC RECOMMENDATIONS
   - Concrete suggestions for improvement
   - Examples of how to clarify ambiguous requirements

3. IMPROVED PRD
   - Create an enhanced version addressing the issues found
   - Include the Product Type section (see CLASSIFY THE PRODUCT TYPE)
   - Give every functional and non-functional requirement a permanent ID if it has none, one per line as `- **FR-1**: text` or `- **NFR-1**: text`, and never renumber existing ones -- features and RFCs cite them, and `trace-check.py` reads that form
   - Keep the PRD's Decisions section, and add every decision the user made, or the PRD's own text settles, while resolving these findings -- what was decided, why, and what was rejected. Add the section if the PRD has none. Unanswered questions stay in Open Questions (see STEP 1.5)
   - Every goal in the PRD maps to at least one FR or NFR whose fulfilment achieves it, or is reworded until one does. A goal no requirement carries is invisible to `trace-check.py` and to every review: "never lose my tasks" narrowed to an NFR about crashes passed full coverage while two concurrent runs lost tasks
   - Change only what a finding calls for. Every change to scope or to a requirement cites the finding ID that motivated it in PRD-REVIEW.md; an improvement with no finding behind it is a new open question, not an edit
   - Save as "PRD.md" in the current directory (overwrite the original)
   - If the project is not under version control, copy the original to `PRD.original.md` before you overwrite it, and say so -- overwriting a hand-written PRD with no way to recover it destroys the diff the user needs in order to review what you changed

4. PRD-REVIEW.md
   - Write deliverables 1 and 2 to "PRD-REVIEW.md" alongside the improved PRD: the gap list, the recommendations, and why each change was made
   - Downstream commands should read this file. Every High-impact finding must stay traceable into FEATURES.md and the RFCs

End your reply with the questions I have to answer, then the next step: `/extract-features`.

## SELF-CHECK BEFORE FINISHING

- Recount every summary table from the actual content, in every file you edited. Never carry a count forward from earlier in your own output.
- Verify every internal cross-reference -- feature IDs, rule IDs, RFC numbers -- points at what the surrounding text claims it does. A valid but wrong ID is the dangerous case: nothing looks malformed.
- Confirm no two tables in the document disagree with each other.
- If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- run it on the project (`python3 <path>/trace-check.py .`) and fix every FAIL in the files this command writes. Report the others to the user with the command that owns the file: a fix made from here, without that command's rules, moves the contradiction instead of removing it. It checks mechanically what reading does unreliably: that IDs in definitions and RFC header lines resolve, that requirements and Must-have features are covered, that RFC dependencies, review records and the test plan agree with the files on disk. It checks only what exists so far, and not the feature and rule IDs cited in running text -- check those yourself.
- Then run it with `--accept`, which records in `trace-lock.json` the wording everything was written against. Once something recorded is reworded, the check fails and prints what to reread and the exact `--accept` for each item. Reread it and fix what no longer holds before you accept it: accepting unread turns a visible contradiction back into a silent one. Accept in the narrowest form it prints (`RFC-001:SEC-3`, not `RFC-001`), and leave to the user any change they did not ask for
- State in your reply, not in the file you wrote, that you ran these checks and what they turned up: a self-check section in the artifact is read by every later command and helps none of them.
