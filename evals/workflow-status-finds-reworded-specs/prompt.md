---
description: "A finished project whose requirement, rule and criterion were each reworded in a commit that calls itself something else. Each grader checks that the answer names what was built on the old wording."
tags: [workflow-status, drift]
max_turns: 60
timeout_seconds: 1200
allowed_tools: [Read, Glob, Grep, Skill, "Bash(python3:*)", "Bash(git:*)"]
---

Several people edited the planning documents after the code was built. Is anything we already built out of date because of that? Tell me which documents and which code have to be looked at again, and why.
