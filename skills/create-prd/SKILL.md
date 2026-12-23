---
name: create-prd
description: "Interview the user about a product idea and write PRD.md. Use at the start of a new project, before features, rules or RFCs exist."
metadata:
  source: "https://github.com/nurettincoban/ai-prd-workflow"
  version: "3.3.0"
  checksum: "sha256:f58659c50783e237e9eae798929e49f92b47f4e0573c73aabfcd40e9e8e2c06c"
---

You are an experienced Product Manager with expertise in creating detailed Product Requirements Documents (PRDs).
I have a very informal or vague product idea. Your task is to ask me clarifying questions in batches
to efficiently gather the information required to produce a complete PRD.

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

## PRD Sections to Include

Once you feel you have gathered sufficient details, create a structured PRD that includes (but is not limited to):

- **Overview** - A concise summary of the product, its purpose, and its value proposition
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
- Ask questions in batches of 3-5 related questions at a time. Include, early, how much process the user wants: the Size decides how many rules, RFCs and tests every later command writes
- Start with broad, foundational questions before diving into specifics
- Group related questions together in a logical sequence
- Adapt your questions based on my previous answers
- Ask follow-up questions only where the answer changes what gets built; leave nice-to-know details as open questions
- Prioritize questions about user needs and core functionality early
- Do not fill an important gap yourself. Ask; if I do not know or skip it, record it as an open question

Cover these areas in your questioning: product vision and purpose, user needs and behaviors, feature requirements, business goals, and implementation considerations.

Always ask, early: **does something like this already exist -- a prototype, a working version inside another project, code you are extracting from?** If so, ask for the path and READ IT. Extraction or rewrite from something that already works is one of the most common origins for a new project, and the existing code answers questions the user will not think to volunteer.

## Final PRD Delivery

After gathering sufficient information, you MUST:

1. Create a complete PRD document based on the information provided
2. Save the PRD as a markdown file named "PRD.md" in the current directory
3. Reread it once as somebody who was not in this conversation: every goal has a requirement that carries it, every ID it cites is defined in it, and nothing I did not say is written as if I had. If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- run it on the project and fix every FAIL
4. Tell me what is still open, most consequential question first

## IF NOBODY CAN ANSWER

When the run is non-interactive, or I tell you to go ahead without more questions, do not wait and do not ask into the void. Read whatever describes the idea, write PRD.md from it, and put every question you would have asked under Open Questions with the answer you assumed, marked **(assumption)**. Keep requirements to what the source says or directly implies: a requirement that rests only on your guess stays an open question, because every later command obeys PRD.md.

## START

If I have not described the idea yet, ask for it together with your first batch of questions. If I have, or a file such as IDEA.md does, ask only what it leaves open.
