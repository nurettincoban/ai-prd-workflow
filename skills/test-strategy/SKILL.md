---
name: test-strategy
description: "Write TEST-STRATEGY.md, a test plan per RFC, before the tests are written."
metadata:
  source: "https://github.com/nurettincoban/ai-prd-workflow"
  version: "3.3.0"
  checksum: "sha256:bd706ffa81db0b57e9e2308766a5ad8b11cd4b6dfecb7943caaa77ab02146b9d"
---

Plan the tests for each RFC before its code is written, so `/implement-rfc` writes the tests that prove the RFC and `/review-rfc` can tell which ones are missing.

## Inputs
- PRD.md for the Product Type section
- FEATURES.md for feature requirements
- RFCs (all or specific ones being tested)
- RULES.md for testing standards
- Existing codebase (if available)

## WHEN ARTIFACTS CONFLICT

Order of authority: PRD.md > FEATURES.md > RULES.md > RFCs > generated plans. Where this prompt's generic guidance conflicts with RULES.md, RULES.md wins. Never resolve a contradiction between two artifacts silently: say which one you followed and why, and flag the other for correction as a list item under `## Open conflicts` in RFCS.md (in the file you write, if RFCS.md does not exist yet), which is the one list later commands read. Use exactly this form, because `trace-check.py` reads it and skips anything else:

`- **C3** (High, open): what contradicts what, which one was followed, and every RFC it touches by ID`

**High** means that a requirement or goal in PRD.md cannot hold: the PRD contradicts itself, or a rule, criterion or built code goes against it and PRD.md alone does not say how to put it right. Do not choose for the user; record it and write nothing that depends on the answer. **Note** means two artifacts disagree and the order above settles it. An unanswered question is not a conflict, however much depends on it: it is an **(assumption)**.

## STEP 0: ESTABLISH THE BASELINE

Before planning anything, run the existing test suite and report the actual baseline: how many tests exist, which files they live in, and what passes or fails. Paste the real output, or on an empty project the one line that says no suite exists.

Throughout the plan, distinguish tests that ALREADY EXIST from tests you are PROPOSING.

If you cannot execute commands in this environment, say so explicitly rather than assuming coverage.

## PRODUCT TYPE

Read the `## Product Type` section of PRD.md and apply only the checks that fit that type. Name only the skips you add to the PRD's list. Read the **Size** there too and scale what you write to it: a Small product gets fewer and shorter sections and only the checks whose failure a user would notice, and a section that does not apply at that size is left out, not filled in. If PRD.md has no such section, or the section records no Size, classify the product and its Size yourself (web app · mobile app · library/SDK · CLI · service/API · data pipeline · game; Small, Medium or Large), say that you did, and recommend running `/verify-prd`.

## THE PLAN, ONE SECTION PER RFC

Save the plan to `TEST-STRATEGY.md`, with one section per RFC headed `## RFC-[ID]: [title]`, in implementation order. That heading is how `/implement-rfc` and `/review-rfc` find the tests for the RFC in front of them, so do not group the plan by test type: a section called "Security testing" is read by nobody at implementation time, and it fills up with checks the product does not need.

In each RFC's section, one row per test, citing the acceptance criterion it proves:

`| Criterion | Test | Level |`

- **Criterion**: the acceptance criterion's number in the RFC -- not a restatement, which would be a second copy to keep in sync. Every criterion gets at least one test, or a stated manual check and why it cannot be automated. If a criterion serves a feature that is not on the RFC's `**Features**` line, correct the header (a wrong header line may be fixed in any RFC) and say so
  A test that proves no single criterion -- a property of the whole product, or a rule such as API-2 -- names that instead (`G2`, `API-2`): borrowing the number of an unrelated criterion makes that criterion look covered
- **Test**: only what the criterion does not already say: the test file, the fixtures, the boundary values, and the result that fails it. Where the criterion already states the whole test, write "as stated" and nothing else
- **Level**: unit, integration, end-to-end, security, performance, or the product type's own equivalent (for a library: numeric correctness, immutability of caller-owned data, determinism, bundle size). Choose the cheapest level that would catch a regression

Add an `Exists?` column (existing, with its file, or proposed) only when STEP 0 found a suite; on a new project every row would say "proposed" and the column goes stale with the first commit.

A test per criterion is not enough on its own. For each property a user relies on -- no data lost, no partial file, the right exit code, the promise in the PRD's goals -- plan one test that fails when that property breaks, and say how it is broken (a killed process, a full disk, two runs at once). A criterion such as "fsync is called before the rename" is met by a test that checks call order, and that test still passes when the bytes written before the fsync are empty.

Below the table, note only what the tests need and the criteria do not say: test data and fixtures, mocks for external services, and prerequisites from earlier RFCs. If RULES.md defines a coverage policy, follow it rather than imposing a percentage of your own.

If `TEST-STRATEGY.md` already exists, update it in place: keep the sections of RFCs whose code exists, whatever their Status, except the rows whose criterion changed: rewrite those from the new wording, then accept them (`--accept TESTS-003:8`). End the file with the gaps that need manual testing, and your reply with the next step: `/implement-rfc` for the first RFC that is Not started or Spec changed.

## SELF-CHECK BEFORE FINISHING

- Recount every summary table from the actual content, in every file you edited.
- Check that every ID you cite -- requirement, feature, rule, RFC -- is about what the surrounding text says it is about. A valid but wrong ID is the dangerous case: nothing looks malformed, and no script can tell.
- If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- run it on the project (`python3 <path>/trace-check.py .`) and fix every FAIL in the files this command writes. Report the others with the command that owns the file: a fix made from here, without that command's rules, moves the contradiction instead of removing it.
- Then run it with `--accept`, which records in `trace-lock.json` the wording everything was written against. For something that was reworded later it prints what to reread and what to accept: fix what no longer holds first, because accepting unread turns a visible contradiction back into a silent one. Accept in the narrowest form it prints (`RFC-001:SEC-3`, not `RFC-001`), and leave to the user any change they did not ask for. `TESTS-` items are accepted only by `/test-strategy`, and `CODE-` items only by `/implement-rfc` for its own RFC: they are the list of rework still to do, and accepting one from another command erases it.
- Report these checks in your reply, not in the file you wrote.
