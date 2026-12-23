## RFC STATUS AND OPEN ITEMS

| Status in RFCS.md | Set by | Next command |
|---|---|---|
| Not started | `/generate-rfcs` | `/implement-rfc` |
| In progress | `/implement-rfc`, when it starts writing code | `/implement-rfc`, to finish |
| Implemented | `/implement-rfc`, when its verification passes | `/review-rfc`, in a new session |
| Changes requested | `/review-rfc`, or `/manage-changes` when it files a bug | `/implement-rfc`, as a rework round |
| Spec changed | `/manage-changes` | `/implement-rfc`, as a rework round |
| Reviewed | `/review-rfc` | none, until a bug or a change reopens it |

When the only thing in the way is an answer from the user -- usually an open High conflict -- the next step is that question, not a command: running `/implement-rfc` again would stop at the same place.
