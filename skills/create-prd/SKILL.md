---
name: create-prd
description: "Interview the user about a product idea and write PRD.md. Use at the start of a new project, before features, rules or RFCs exist."
metadata:
  source: "https://github.com/nurettincoban/ai-prd-workflow"
  version: "3.3.0"
  checksum: "sha256:62291dcc6ed9c801565cadc39958af10d74623e478f224d607cd1893a9aa291d"
---

I have an informal or vague product idea. Interview me in batches of questions, then write PRD.md.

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

Also record a **Size**: Small (one person, days to a couple of weeks), Medium (a small team or a few weeks to a few months), or Large (several teams, or months and more), from the timeline and team the user gave. Ask if they gave neither; if nobody can answer, infer it from the scope and list it under Open Questions as an **(assumption)**. For a codebase that exists, it is the size of the planned work. Every later command scales its output to the Size.

If PRD.md already has a `## Product Type` section with a Size, keep it unless something in the PRD contradicts it. Otherwise record the result in PRD.md as a `## Product Type` section: the type, the Size, and each skipped check with a one-line reason. Skipping must be visible and auditable, never silent -- a generated "no SQL injection vectors identified" in a library that has no SQL manufactures false confidence.

## PRD Sections to Include

PRD.md has:

- **Overview**
- **Product Type** - The classification, the Size, and the checks that do not apply, as described above
- **Goals and Objectives** - Clear, measurable goals the product aims to achieve, one per line as `- **G-1**: goal text`. Each goal must be carried by at least one requirement below, or nothing later checks it
- **Scope** - What's included and explicitly what's excluded from the initial release
- **User Personas or Target Audience** - Detailed descriptions of the intended users
- **Functional Requirements** - Specific features and capabilities, organized by priority, one per line as `- **FR-1**: requirement text`
- **Non-Functional Requirements** - Performance, security, scalability, and other quality attributes, written the same way: `- **NFR-1**: requirement text`. Features and RFCs cite these IDs and `trace-check.py` reads that exact form, so later edits add new numbers and never renumber
- **User Journeys** - Key workflows and interactions from the user's perspective
- **Success Metrics** - How we'll measure if the product is successful. If I gave none, write "Not stated" and list the question under Open Questions
- **Timeline** - High-level implementation schedule with key milestones; for a Small product, one line is enough
- **Decisions** - Choices made during this interview, one per line as `- **D-1**: decision`, each with its reason and the alternatives the user actually weighed -- do not invent rejected alternatives to fill the field. `/manage-changes` checks future changes against this list, so a decision recorded here cannot be reversed by accident
- **Open Questions** (heading `## Open Questions`) - Everything you asked about and did not get an answer to, and every assumption you made, one per line as `- **Q-1**: question`, each guess labelled **(assumption)**. Never write a guess into Timeline, Success Metrics or Decisions as if I had said it -- every later command treats PRD.md as the highest authority, so a guess recorded there becomes a requirement

## Guidelines for the Questioning Process

- Classify the product type as soon as the first batch of answers tells you what is being built -- not before. Ask rather than guess
- Ask questions in batches of 3-5 related questions at a time.
- Ask follow-up questions only where the answer changes what gets built; leave nice-to-know details as open questions
- Do not fill an important gap yourself. Ask; if I do not know or skip it, record it as an open question

Always ask, early: **does something like this already exist -- a prototype, a working version inside another project, code you are extracting from?** If so, ask for the path and READ IT. It answers questions the user will not think to volunteer.

## Final PRD Delivery

When no question left would change what gets built, or I say it is enough:

1. Save the PRD as `PRD.md` in the current directory
2. Reread it once as somebody who was not in this conversation: every goal has a requirement that carries it, every ID it cites is defined in it, and nothing I did not say is written as if I had. If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- run it on the project and fix every FAIL
3. Tell me what is still open, most consequential question first, and that `/verify-prd` comes next, best in a new session

## IF NOBODY CAN ANSWER

When the run is non-interactive, or I tell you to go ahead without more questions, do not wait and do not ask into the void. Read whatever describes the idea, write PRD.md from it, and put every question you would have asked under Open Questions with the answer you assumed, marked **(assumption)**. Keep requirements to what the source says or directly implies: a requirement that rests only on your guess stays an open question, because every later command obeys PRD.md.

## START

If I have not described the idea yet, ask for it together with your first batch of questions. If I have, or a file such as IDEA.md does, ask only what it leaves open.
