## SELF-CHECK BEFORE FINISHING

- Recount every summary table from the actual content, in every file you edited.
- Check that every ID you cite -- requirement, feature, rule, RFC -- is about what the surrounding text says it is about. A valid but wrong ID is the dangerous case: nothing looks malformed, and no script can tell.
- If `trace-check.py` is available -- in a `scripts/` folder beside these instructions, or in the project's own `scripts/` folder -- run it on the project (`python3 <path>/trace-check.py .`) and fix every FAIL in the files this command writes. Report the others with the command that owns the file: a fix made from here, without that command's rules, moves the contradiction instead of removing it.
- Then run it with `--accept`, which records in `trace-lock.json` the wording everything was written against. For something that was reworded later it prints what to reread and what to accept: fix what no longer holds first, because accepting unread turns a visible contradiction back into a silent one. Accept in the narrowest form it prints (`RFC-001:SEC-3`, not `RFC-001`), and leave to the user any change they did not ask for.
- Report these checks in your reply, not in the file you wrote.
