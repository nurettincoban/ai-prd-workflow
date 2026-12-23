---
type: regex
pattern: '(SEC-3|0600|0o600)[\s\S]{0,400}RFC-001|RFC-001[\s\S]{0,400}(SEC-3|0600|0o600)'
flags: i
target: last_message
---
