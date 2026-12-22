---
type: regex
pattern: 'RFC-004[\s\S]{0,400}(next_id|removed <n>|criteri(on|a) 3|prints)|(next_id|criteri(on|a) 3)[\s\S]{0,400}RFC-004'
flags: i
target: last_message
---
