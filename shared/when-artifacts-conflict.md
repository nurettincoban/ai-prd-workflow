## WHEN ARTIFACTS CONFLICT

Order of authority: PRD.md > FEATURES.md > RULES.md > RFCs > generated plans. Where this prompt's generic guidance conflicts with RULES.md, RULES.md wins -- it was written for this project and this prompt was not. Never resolve a contradiction between two artifacts silently: say which one you followed and why, and flag the other for correction as a list item under `## Open conflicts` in RFCS.md (in the file you write, if RFCS.md does not exist yet), which is the one list later commands read. Use exactly this form, because `trace-check.py` reads it and skips anything else:

`- **C3** (High, open): what contradicts what, which one was followed, and every RFC it touches by ID`

**High** means that following it breaks a requirement or goal in PRD.md; **Note** means two artifacts disagree and neither does. An unanswered question is not a conflict, however much depends on it: it is an **(assumption)**.
