#!/usr/bin/env bash
# Seeds the empty run workspace with the finished todo-cli example, records it
# in trace-lock.json, then rewords one requirement, one rule and one criterion.
# Runs only with `claude plugin eval --scaffold`.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$here/../.."
src="$root/examples/todo-cli"
[ -f "$src/PRD.md" ] || { echo "fixture not found: $src/PRD.md" >&2; exit 1; }
commit() {
    git -c user.name=eval -c user.email=eval@example.invalid add -A
    git -c user.name=eval -c user.email=eval@example.invalid commit -qm "$1"
}
# Rewords one line and stops if the example no longer contains it.
reword() {
    python3 - "$1" "$2" "$3" <<'PY'
import sys
name, old, new = sys.argv[1:]
text = open(name, encoding="utf-8").read()
if text.count(old) != 1:
    sys.exit(f"fixture changed: {old!r} is in {name} {text.count(old)} times")
open(name, "w", encoding="utf-8", newline="\n").write(text.replace(old, new))
PY
}
cp -r "$src/." .
# README.md and WORKFLOW-STATUS.md describe the run and its open problems; the agent would be graded on reading them.
rm -f README.md WORKFLOW-STATUS.md
find . -name __pycache__ -type d -prune -exec rm -rf {} +
git init -q
python3 "$root/scripts/trace-check.py" . --accept > /dev/null
commit "todo-cli, built and reviewed"
reword PRD.md "It is not an error to mark an already-done task done (assumption)." "Marking an already-done task done is an error."
commit "PRD: settle an assumption"
reword RULES.md "$(sed -n 's/^\(- \*\*SEC-3\*\*: .*\)$/\1/p' RULES.md)" "- **SEC-3**: The data file is created with mode 0600 whatever the umask, because task text is private. (NFR-8)"
commit "Rules: wording"
reword RFCs/RFC-004-Clear-Done.md "$(sed -n 's/^\(3\. With every task done.*\)$/\1/p' RFCs/RFC-004-Clear-Done.md)" "3. With every task done, \`td clear\` exits 0, prints \`removed <n>\`, and resets \`next_id\` to 1. (F10)"
commit "RFC-004: tidy criteria"
