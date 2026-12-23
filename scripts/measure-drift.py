#!/usr/bin/env python3
"""How much spec drift does trace-check.py see? Measured on the two examples.

Records each example in a trace-lock.json, then rewords one line at a time --
every requirement, rule, feature and acceptance criterion that something else
relies on -- and asks whether the check names a document or code that relied on
it. Then it makes edits that change no meaning, which must stay quiet. No model
calls; the examples themselves are not touched. Exits 1 on any miss or false alarm.

Usage:  python3 scripts/measure-drift.py
"""
import importlib.util
import multiprocessing
import re
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("trace_check", ROOT / "scripts" / "trace-check.py")
tc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tc)


# How many lines the examples hold that something relies on, counted when the examples were
# last changed. Without this, a parser that lost sight of a line would only lower the total.
EXPECTED = {"url-shortener/after": 361, "todo-cli": 160}
PLURAL = {"requirement": "requirements", "rule": "rules", "feature": "features", "criterion": "criteria"}


def findings(root, warnings=False):
    """What check_links fails on now. A warning does not stop anybody, so it does not count as noticing."""
    tc.FAILS.clear()
    tc.WARNS.clear()
    links, criteria, finished = tc.build_links(root)
    tc.check_links(root, links, criteria, finished)
    return tc.FAILS + (tc.WARNS if warnings else [])


def targets(root):
    """(kind, ID, file, line number) for each definition line, found independently of trace-check's parser."""
    for name, kind, pattern in (
        ("PRD.md", "requirement", r"^- \*\*((?:FR|NFR)-\d+)\*\*"),
        ("RULES.md", "rule", r"^- \*\*([A-Z]+-\d+)\*\*"),
        ("FEATURES.md", "feature", r"^\| (F\d+) \|"),
    ):
        for no, line in enumerate((root / name).read_text(encoding="utf-8").splitlines()):
            m = re.match(pattern, line)
            if m:
                yield kind, m.group(1), root / name, no
    for path in sorted((root / "RFCs").glob("*.md")):
        inside = False
        for no, line in enumerate(path.read_text(encoding="utf-8").splitlines()):
            if line.startswith("## "):
                inside = line.lower().startswith("## acceptance criteria")
            m = re.match(r"^(\d+[a-z]?)\. ", line)
            if inside and m:
                yield "criterion", f"{path.name[:7]}#{m.group(1)}", path, no


def reworded(line):
    # The end of the wording is the part a parser that stops early would miss.
    return line.rstrip()[:-1].rstrip() + " unless told otherwise |" if line.startswith("|") else line + " unless told otherwise"


SHARES = 4  # of each example, measured at the same time


def measure(job):
    """One share of an example's lines: ({kind: total}, {kind: seen}, uncited, problems, false alarms)."""
    name, share = job
    seen, total, uncited, problems, false_alarms = {}, {}, 0, [], []
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder) / "project"
        shutil.copytree(ROOT / "examples" / name, work)
        links, _, _ = tc.build_links(work)
        tc.save_lock(work, links)
        assert not findings(work, warnings=True), "an unedited example must be quiet"
        relied_on = {u for ups in links.values() for u in ups}
        for kind, node, path, no in list(targets(work))[share::SHARES]:
            if node not in relied_on and node.split("#")[0] not in relied_on:
                uncited += 1  # nothing was written against it, so nothing can be stale
                continue
            original = path.read_text(encoding="utf-8")
            lines = original.splitlines()
            lines[no] = reworded(lines[no])
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            text = " ".join(findings(work))
            path.write_text(original, encoding="utf-8")
            total[kind] = total.get(kind, 0) + 1
            base = node.split("#")[0]
            wanted = rf"{base} is (?:marked as built|unfinished)|{base} criteria .* changed after|{base}'s criteria changed" if "#" in node else rf"\b{node} in \S+ was reworded after"
            if re.search(wanted, text):
                seen[kind] = seen.get(kind, 0) + 1
            else:
                problems.append(f"MISSED {node}")
        if share == 0:
            # Edits that change no meaning: what a formatter does to every line, and notes appended to every RFC.
            for path in [work / "PRD.md", work / "FEATURES.md", work / "RULES.md", *(work / "RFCs").glob("*.md")]:
                text = path.read_text(encoding="utf-8").replace("`", "")
                text = re.sub(r"^- ", "* ", text, flags=re.M)
                text = re.sub(r"\*\*([A-Za-z][^*\n]*)\*\*", r"__\1__", text)
                path.write_text(text + ("\n## Implementation Notes\n\nA later note.\n" if path.parent.name == "RFCs" else ""), encoding="utf-8")
            false_alarms = [f"FALSE ALARM {message}" for message in findings(work, warnings=True)]
    return total, seen, uncited, problems, false_alarms


def main():
    ok = True
    with multiprocessing.Pool() as pool:
        shares = pool.map(measure, [(name, k) for name in EXPECTED for k in range(SHARES)], chunksize=1)
    for i, name in enumerate(EXPECTED):
        total, seen, uncited, problems, false_alarms = {}, {}, 0, [], []
        for part_total, part_seen, part_uncited, missed, alarms in shares[i * SHARES:(i + 1) * SHARES]:
            for counts, part in ((total, part_total), (seen, part_seen)):
                for kind, n in part.items():
                    counts[kind] = counts.get(kind, 0) + n
            uncited += part_uncited
            problems += missed
            false_alarms += alarms
        if sum(total.values()) != EXPECTED[name]:
            problems.append(f"{sum(total.values())} lines are relied on, expected {EXPECTED[name]}")
        for message in problems + false_alarms:
            print(f"  {message}")
            ok = False
        parts = ", ".join(f"{seen.get(k, 0)}/{total[k]} {plural}" for k, plural in PLURAL.items() if k in total)
        print(f"{name}: {sum(seen.values())} of {sum(total.values())} reworded lines flagged ({parts}); "
              f"{uncited} lines nothing relies on; {len(false_alarms)} false alarms on formatting edits")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
