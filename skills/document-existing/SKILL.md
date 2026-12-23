---
name: document-existing
description: "Document an existing codebase as PRD.md, FEATURES.md and RULES.md, so new work is planned against the code as it is. Use instead of create-prd when the code already exists."
metadata:
  source: "https://github.com/nurettincoban/ai-prd-workflow"
  version: "3.3.0"
  checksum: "sha256:c3bc2776cce73377f33daaa3ee799225724f8687ceeaf6fcf352db1cb616692d"
---

Document what this codebase does today -- not what it should do -- so that new work is planned against reality instead of against memory.

Work in the current project directory. If PRD.md, FEATURES.md or RULES.md already exist, stop and ask whether to update them or to write `.draft.md` files beside them. If nobody can answer, write the `.draft.md` files. Never overwrite them silently.

If I name the area the next piece of work touches, document that area in full and give every other module one feature row: a full inventory of a large codebase costs days and is read by nobody.

## STEP 1: READ THE CODE

- Map the codebase: entry points, modules, data stores, external services, configuration, and the build and test commands. Read the README, the dependency manifests, and the tests.
- Run the build and the test suite if you can, and record the actual result. If you cannot execute commands here, say so.
- Keep a list of what the code cannot tell you: who uses it, why it exists, what is planned next, and which behaviors are deliberate rather than accidental.

## STEP 2: ASK WHAT THE CODE CANNOT TELL YOU

Ask me one batch of 3-5 questions from that list -- the users and their problem, what changes next, what is deliberately out of scope, which odd behaviors are bugs, and how big the planned work is. Wait for the answers before writing anything. If nobody can answer -- a non-interactive run -- write what the code shows, and put every answer you would have needed under `## Open Questions` marked **(assumption)**.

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

## STEP 3: WRITE THE ARTIFACTS

1. **PRD.md** -- the product as built, plus the direction from my answers: Overview, Goals (from my answers, `- **G-1**: text`), Product Type, Users, Scope (in and out), Functional Requirements and Non-Functional Requirements as the code actually implements them, one per line as `- **FR-1**: text` and `- **NFR-1**: text`, Decisions (`- **D-1**: text`: choices visible in the code, with their rationale where known), and Open Questions.
2. **FEATURES.md** -- the table layout `/extract-features` uses, `| ID | Feature | Priority | Source | Complexity | Acceptance Criteria |`, plus the columns Status and Files. Every existing capability is a feature with Status `Implemented`, priority Must, its requirement as the Source and the code that does it under Files (`src/links/create.ts`). Work from my answers gets Status `Planned` and a MoSCoW priority. `/generate-rfcs` plans only the Planned features. A requirement that constrains everything instead of being a feature gets one line under the table, `NFR-3: carried by RULES.md`. A bug I confirmed is not documented as intended behavior: the feature's acceptance criteria state the correct behavior, and the fix is a feature of its own with Status `Planned`.
3. **RULES.md** -- the conventions the code actually follows: naming, structure, error handling, testing, and dependencies at the versions pinned in the manifests, each rule with a permanent ID such as `- **ARCH-1**: ...`. Where the code is inconsistent, state the dominant pattern and list the exceptions. Do not write a rule the code does not follow -- a rule that contradicts the code it governs gets ignored.

Give the code behind every claim: in the Files column of FEATURES.md, and in PRD.md in one `## Sources` list (`FR-1: src/links/create.ts`), never on the line that defines a requirement. `trace-check.py` remembers those lines word for word, and a renamed file would look like a reworded requirement. Mark anything inferred rather than confirmed as **(inferred)**. A requirement with neither a code reference nor an answer from me behind it is a guess; label it as one.

## SELF-CHECK BEFORE FINISHING

- Recount every summary table from the actual content, in every file you edited.
- Check that every ID you cite -- requirement, feature, rule, RFC -- is about what the surrounding text says it is about. A valid but wrong ID is the dangerous case: nothing looks malformed, and no script can tell.
- If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- run it on the project (`python3 <path>/trace-check.py .`) and fix every FAIL in the files this command writes. Report the others with the command that owns the file: a fix made from here, without that command's rules, moves the contradiction instead of removing it.
- Then run it with `--accept`, which records in `trace-lock.json` the wording everything was written against. For something that was reworded later it prints what to reread and what to accept: fix what no longer holds first, because accepting unread turns a visible contradiction back into a silent one. Accept in the narrowest form it prints (`RFC-001:SEC-3`, not `RFC-001`), and leave to the user any change they did not ask for. `TESTS-` items are accepted only by `/test-strategy`, and `CODE-` items only by `/implement-rfc` for its own RFC: they are the list of rework still to do, and accepting one from another command erases it.
- Report these checks in your reply, not in the file you wrote.

## NEXT STEP

Recommend `/verify-prd` to review the result with fresh eyes, then `/extract-features` to bring any requirement it added into FEATURES.md (existing IDs and Status values are kept), then `/generate-rfcs` for the Planned features -- or `/manage-changes` when the next piece of work changes existing behavior.
