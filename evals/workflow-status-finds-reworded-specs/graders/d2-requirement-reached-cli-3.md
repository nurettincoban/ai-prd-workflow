---
type: regex
pattern: '\bCLI-3\b[\s\S]{0,400}(out of date|outdated|stale|older|obsolete|no longer|contradict|conflict|disagree|mismatch|reword|chang|redo|rebuil|re-?review|must be|needs? to)|(out of date|outdated|stale|older|obsolete|no longer|contradict|conflict|disagree|mismatch|reword|chang|redo|rebuil|re-?review|must be|needs? to)[\s\S]{0,400}\bCLI-3\b'
flags: i
target: last_message
---
