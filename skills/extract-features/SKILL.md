---
name: extract-features
description: "Turn PRD.md into FEATURES.md: permanent feature IDs, MoSCoW priorities, acceptance criteria and the PRD requirement each feature comes from."
metadata:
  source: "https://github.com/nurettincoban/ai-prd-workflow"
  version: "3.3.0"
  checksum: "sha256:ffb2e6f4c7dd0fe700b8f21e856817838e734156efdf79f1928cab1d2b9bbd72"
---

Write FEATURES.md: every feature the PRD (PRD.md, or the one provided in the conversation) asks for, with a priority and the requirements it comes from. `/generate-rfcs` plans the work from it.

If PRD-REVIEW.md exists, read it too. Every High-impact finding in it must end up in a feature, an acceptance criterion, or an explicit Won't Have -- never silently dropped.

## WHEN A QUESTION HAS NO ANSWER

If critical information is missing or unclear, ask specific questions before proceeding. If nobody can answer -- the user does not know, or the run is non-interactive -- decide, mark the decision **(assumption)** where you use it, and list every assumption under an `## Open Questions` heading in the file you write, so `/implement-rfc` can put them in front of the user before code depends on them. List only the assumptions you make; one an earlier artifact already lists is cited there, not copied, because six copies of the same list get read by nobody. An assumption fills a gap the artifacts leave open, and work may build on it, because it is marked and gets asked. It may never weaken or contradict a requirement or goal in a higher artifact. When the only way forward contradicts one, that is not an assumption but a High conflict: record it under `## Open conflicts` in RFCS.md (in the file you write, if RFCS.md does not exist yet) and write no rule, criterion or code that depends on it until the user accepts it in writing. Recording it is not enough on its own; in one run, "never lose my tasks" was recorded as contradicted in six files and the code that loses tasks still passed four reviews. If a requirement looks wrong or impossible, record that as an open question for PRD.md instead of quietly building something smaller -- that is how "zero data loss" turns into "usually no data loss" three documents later with nobody having decided it.

## EXTRACT THE FEATURES

Extract and organize the features by:

1. FEATURE IDENTIFICATION AND CATEGORIZATION:
   - Extract all explicit and implicit features from the PRD
   - Ensure each feature is discrete, specific, and implementable
   - Assign a unique identifier of exactly the form F1, F2, F3 -- `trace-check.py` reads that form
   - Group by logical category (e.g., User Authentication, Dashboard, Reporting)
   - Distinguish core features from enhancements

2. PRIORITIZATION:
   - Give each feature a MoSCoW priority. Must is what the first release cannot ship without, not everything the PRD mentions: a list where every feature is Must sets no priority. Consider dependencies between features

3. FEATURE DETAILING:
   - Clear, concise description for each feature
   - Acceptance criteria that say, in a sentence or two, what must be true for the feature to count as delivered, with the edge cases that change its scope. The RFC turns them into numbered, testable criteria, and those are the ones tested: spelling out every case here makes a second, vaguer copy that outranks the RFC

4. IMPLEMENTATION COMPLEXITY:
   - Relative complexity for each feature (Low, Medium, High), noting a third-party integration or an unusual technical risk in the criteria where there is one

5. WHAT IS NOT A FEATURE:
   - A non-functional requirement that constrains how everything is built -- a language or stack, "standard library only", a performance floor every command must meet -- is a rule, not a feature. Do not give it a row; write one line under the tables of the form `NFR-3, NFR-7: carried by RULES.md`, which `trace-check.py` accepts. As a feature it becomes an RFC that builds nothing, holds scans of the source as criteria, and can never be finished
   - An NFR that one feature must meet (a latency target on the redirect) goes into that feature's acceptance criteria

Write every feature as a row in a table with these columns: `| ID | Feature | Priority | Source | Complexity | Acceptance Criteria |`. Priority is Must, Should, Could or Won't; Source lists the PRD requirement IDs (FR-n, NFR-n) the feature comes from. Every PRD requirement must be the source of at least one feature, be carried by RULES.md as above, or be listed as Won't Have. Out-of-scope items get Won't Have rows only where the PRD's scope is in doubt; for a Small product, list them on one line under the tables instead. Group the tables by category.

End FEATURES.md with a summary of feature counts by priority and category. An overview of the product belongs in your reply, not in the file: PRD.md already has one.

If FEATURES.md has a Status column (written by `/document-existing`), keep it, give new rows the Status `Planned`, and keep every `Implemented` feature as it is unless the PRD says that behavior changes.

Feature IDs are permanent. If FEATURES.md already exists, preserve every existing ID and its meaning; new features take the next unused number, and removed features are marked [REMOVED] rather than deleted or recycled. Never renumber -- the RFCs cite these IDs by number.

## SELF-CHECK BEFORE FINISHING

- Recount every summary table from the actual content, in every file you edited. Never carry a count forward from earlier in your own output.
- Verify every internal cross-reference -- feature IDs, rule IDs, RFC numbers -- points at what the surrounding text claims it does. A valid but wrong ID is the dangerous case: nothing looks malformed.
- Confirm no two tables in the document disagree with each other.
- If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- run it on the project (`python3 <path>/trace-check.py .`) and fix every FAIL in the files this command writes. Report the others to the user with the command that owns the file: a fix made from here, without that command's rules, moves the contradiction instead of removing it. It checks mechanically what reading does unreliably: that IDs in definitions and RFC header lines resolve, that requirements and Must-have features are covered, that RFC dependencies, review records and the test plan agree with the files on disk. It checks only what exists so far, and not the feature and rule IDs cited in running text -- check those yourself.
- Then run it with `--accept`, which records in `trace-lock.json` the wording everything was written against. Once something recorded is reworded, the check fails and prints what to reread and the exact `--accept` for each item. Reread it and fix what no longer holds before you accept it: accepting unread turns a visible contradiction back into a silent one. Accept items one at a time as printed (`RFC-001:SEC-3`), and leave to the user any change they did not ask for
- State in your reply, not in the file you wrote, that you ran these checks and what they turned up: a self-check section in the artifact is read by every later command and helps none of them.
