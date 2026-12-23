---
name: generate-rules
description: "Write RULES.md, the project standards the AI must follow, with registry-verified dependency versions and permanent rule IDs."
metadata:
  source: "https://github.com/nurettincoban/ai-prd-workflow"
  version: "3.3.0"
  checksum: "sha256:dff0ee5c55bce00742c6abe2ffaa892b34d5b4a47fd39a72f00f612e416b03cc"
---

Write RULES.md from PRD.md and FEATURES.md, or from the documents provided in the conversation. If PRD-REVIEW.md exists, read it as well: the decisions recorded there constrain the rules.

RULES.md holds the project-wide conventions every RFC must follow, so an agent writing any part of the code makes the same choices. It is read by every `/implement-rfc` and checked rule by rule by every `/review-rfc`, so each rule costs attention in every later step.

## WHEN A QUESTION HAS NO ANSWER

Ask when critical information is missing. If nobody can answer -- the user does not know, or the run is non-interactive -- decide, mark the decision **(assumption)** where you use it, and list it under `## Open Questions` in the file you write, so `/implement-rfc` can put it in front of the user before code depends on it. An assumption an earlier artifact already lists is cited, not copied.

An assumption fills a gap. It may never weaken or contradict a requirement or goal in a higher artifact, even one that looks wrong or impossible: that is how "zero data loss" turns into "usually no data loss" three documents later with nobody having decided it. When the only way forward contradicts one, record a High conflict under `## Open conflicts` in RFCS.md (in the file you write, if RFCS.md does not exist yet), and write no rule, criterion or code that depends on it until the user accepts it in writing. Recording it is not enough on its own: in one run, "never lose my tasks" was recorded as contradicted in six files, and the code that loses tasks still passed four reviews.

## PRODUCT TYPE

Read the `## Product Type` section of PRD.md and apply only the checks that fit that type. Name only the skips you add to the PRD's list. Read the **Size** there too and scale what you write to it: a Small product gets fewer and shorter sections and only the checks whose failure a user would notice, and a section that does not apply at that size is left out, not filled in. If PRD.md has no such section, or the section records no Size, classify the product and its Size yourself (web app · mobile app · library/SDK · CLI · service/API · data pipeline · game; Small, Medium or Large), say that you did, and recommend running `/verify-prd`.

## GROUND THE RULES IN EXISTING CODE

If a reference implementation, prototype, or existing codebase is available, READ IT and derive naming, structural, and idiom rules from it. Consistency with existing code beats theoretical best practice -- a rule that contradicts the code it governs gets ignored.

Generate the RULES.md by:

1. TECHNOLOGY STACK DEFINITION:
   - Identify core technologies mentioned or implied in the PRD/features
   - Specify versions for each technology, and VERIFY every one against the actual registry before writing it down (`npm view <pkg> version`, `pip index versions <pkg>`, or the registry's latest endpoint). For a language or runtime, state the minimum supported version the project needs and check that the release is still maintained; `latest` means nothing there. If you cannot check, take the version installed here as the minimum and mark it "unverified". If you cannot verify a package version, write `latest` and mark it "unverified" -- never state a version number from memory. Your training data is older than the registry

2. TECHNICAL PREFERENCES:
   - Naming conventions for files, components, variables, etc.
   - Folder structure and architectural patterns -- only where the PRD or existing code already fixes them. Design that the RFCs have not done yet does not belong in rules: a rule written ahead of the design ends up in conflict with the RFC that does the design, and outranks it
   - Security practices and requirements

3. DEVELOPMENT STANDARDS:
   - Testing requirements and coverage expectations
   - Error handling and logging requirements
   - Accessibility and responsive-design requirements, only if the Product Type has a UI

4. EVERY RULE MUST BE CHECKABLE:
   - Write a rule only if a reviewer could point at a line of code that breaks it. "Write clean, maintainable code" fails that test; "Functions that touch the database take a transaction parameter" passes
   - A rule applies to every RFC. How one command or feature behaves is an acceptance criterion in FEATURES.md or an RFC, not a rule, and a test case ("a test adds two tasks and removes one") is not a rule either. Rules that restate behavior become a second copy of the spec that outranks the RFCs, and the RFCs then need exceptions to it
   - Never write a rule whose only source is an assumption: a guess written as a rule gets a permanent ID, outranks the RFCs and is enforced by every review. Leave it as an open question. The one exception is the stack: when neither PRD nor code fixes the language and nobody can answer, every RFC still needs the same one, so write one rule marked **(assumption)** and list it under Open Questions
   - Never write two rules that check the same thing
   - The categories above are prompts, not quotas. With no existing code and no mandated stack, a short RULES.md is correct: for a Small product, about ten rules; leave out a category that has nothing project-specific to say
   - Do not restate priorities or phasing here: they live in FEATURES.md and RFCS.md, and a second copy drifts

5. RULE IDS:
   - Give every rule a permanent ID with a short category prefix, written as `- **SEC-3**: rule text` (ARCH-1, API-2, SEC-3, TEST-1, ...). Do not use FR, NFR, REQ, US, RFC, CODE or TESTS as a category: `trace-check.py` uses those for requirements, RFCs, built code and test plans
   - IDs are append-only, like feature IDs. If RULES.md already exists, keep every existing ID and its meaning, give new rules the next unused number in their category, and mark retired rules [REMOVED] instead of deleting or reusing them

6. AGENT CONFIGURATION:
   - If the project uses an AI coding agent, recommend in your reply (do not write the files unless asked) wiring RULES.md into its config so the rules stay in context: reference it from CLAUDE.md (Claude Code), AGENTS.md (Codex and others), or .cursor/rules/ (Cursor)

RULES.md holds the rules and nothing else. An overview of the project, if you give one, belongs in your reply: PRD.md already has one, and every later command reads this file in full. End the reply with the next step: `/generate-rfcs`.

## SELF-CHECK BEFORE FINISHING

- Recount every summary table from the actual content, in every file you edited.
- Check that every ID you cite -- requirement, feature, rule, RFC -- is about what the surrounding text says it is about. A valid but wrong ID is the dangerous case: nothing looks malformed, and no script can tell.
- If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- run it on the project (`python3 <path>/trace-check.py .`) and fix every FAIL in the files this command writes. Report the others with the command that owns the file: a fix made from here, without that command's rules, moves the contradiction instead of removing it.
- Then run it with `--accept`, which records in `trace-lock.json` the wording everything was written against. For something that was reworded later it prints what to reread and what to accept: fix what no longer holds first, because accepting unread turns a visible contradiction back into a silent one. Accept in the narrowest form it prints (`RFC-001:SEC-3`, not `RFC-001`), and leave to the user any change they did not ask for. `TESTS-` items are accepted only by `/test-strategy`, and `CODE-` items only by `/implement-rfc` for its own RFC: they are the list of rework still to do, and accepting one from another command erases it.
- Report these checks in your reply, not in the file you wrote.
