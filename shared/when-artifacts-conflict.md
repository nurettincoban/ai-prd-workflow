## WHEN ARTIFACTS CONFLICT

Order of authority: PRD.md > FEATURES.md > RULES.md > RFCs > generated plans. Where this prompt's generic guidance conflicts with RULES.md, RULES.md wins -- it was written for this project and this prompt was not. Never resolve a contradiction between two artifacts silently: say which one you followed and why, and flag the other for correction as a list item under `## Open conflicts` in RFCS.md (in the file you write, if RFCS.md does not exist yet), which is the one list later commands read. Use exactly this form, because `trace-check.py` reads it and skips anything else:

`- **C3** (High, open): what contradicts what, which one was followed, and every RFC it touches by ID`

**High** means that a requirement or goal in PRD.md cannot hold: the PRD contradicts itself, or a rule, criterion or built code goes against it and PRD.md alone does not say how to put it right. Do not choose for the user; record it and write nothing that depends on the answer. **Note** means two artifacts disagree and the order above settles it. An unanswered question is not a conflict, however much depends on it: it is an **(assumption)**.
