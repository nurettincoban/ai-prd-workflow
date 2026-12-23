#!/usr/bin/env python3
"""Deterministic traceability check for an ai-prd-workflow project.

Checks what a script can check reliably -- that IDs exist, that every
requirement and Must-have feature is covered, that RFC dependencies point
backwards, that the index and the review records agree with the files on
disk, and that no RFC is marked Reviewed while its last review round says
NEEDS WORK or a High conflict touching it is still open. Whether a reference points at the RIGHT thing is still a judgement
call for the reviewer; this only guarantees it points at SOMETHING.

It also remembers what each document was written against. trace-lock.json
holds the wording of every requirement, rule, feature and criterion that
something else relies on. When one is reworded later, whatever was written or
built on the old wording fails the check until someone rereads it and accepts
the new wording by name. Commit trace-lock.json with the documents.

Usage:  python3 trace-check.py [project-dir]
        python3 trace-check.py [project-dir] --accept [ID ...]
        python3 trace-check.py [project-dir] --impact ID [ID ...]
        python3 trace-check.py [project-dir] --since GIT-REF [--tests DIR]
  --accept   Without IDs: record whatever is not recorded yet; what changed is
             never accepted this way. With IDs: accept the new wording for what
             you reread. F8:FR-3 accepts one change for one item; F8 accepts every
             change under it. RFC-003 is the document, TESTS-003 its part of
             TEST-STRATEGY.md, CODE-003 the code built from it, and CODE-003:7 that
             code against criterion 7
             (CODE-003:rest: against the text of that section outside the numbers). 'service=>system' accepts every change that is
             only that word replaced.
  --impact   List everything downstream of an ID, before you change it.
  --since    Compare trace-lock.json with the one in that commit or branch: fail if
             it or a link in it was removed, and list what was accepted since, so
             whoever reviews the change sees it. The GitHub Action passes the base branch.
  --tests    Where to look for tags such as RFC-003#7, when the tests are not in
             the project folder.
  --version  Print the version of this script.
Exit:   0 = no failures (warnings allowed), 1 = at least one failure,
        2 = usage error (a path that is not a directory, an unknown option or ID).
Needs:  Python 3.8+, standard library only.
"""
import difflib
import hashlib
import itertools
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

VERSION = "3.3.0"
FAILS = []
WARNS = []
NOTES = []
STEPS = []  # steps of the prompts that were skipped: one line, because a project may use only this check


def fail(msg):
    FAILS.append(msg)


def warn(msg):
    WARNS.append(msg)


def printable(text):
    """Without control characters: a file name may hold a line break, and a CI log reads some lines as commands."""
    return re.sub(r"[\x00-\x09\x0b-\x1f\x7f]|\n(?! {8})", "?", text)


def read(path):
    return path.read_text(encoding="utf-8", errors="replace")


def split_row(line):
    """Cells of a markdown table row, without the outer pipes."""
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_separator(line):
    return bool(re.match(r"^\s*\|?\s*:?-{3,}", line))


def is_ruler(line):
    """The |---|:--:| line of a table."""
    return "|" in line and re.fullmatch(r"\s*\|?(?:\s*:?-{3,}:?\s*\|?)+\s*", line) is not None


def tables(text):
    """Yield (header_cells, [row_cells, ...], heading) for every markdown table."""
    lines = text.splitlines()
    heading = ""
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("#"):
            heading = line.lstrip("#").strip()
        if line.strip().startswith("|") and i + 1 < len(lines) and is_separator(lines[i + 1]):
            header = split_row(line)
            rows = []
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(split_row(lines[i]))
                i += 1
            yield header, rows, heading
            continue
        i += 1


def priority_of(text):
    t = text.lower()
    if t.startswith("must"):
        return "Must"
    if t.startswith("should"):
        return "Should"
    if t.startswith("could"):
        return "Could"
    if t.startswith("won"):
        return "Won't"
    return None


# ---------------------------------------------------------------- PRD.md
ID_NUMBER = r"(?:-[A-Z][A-Z0-9]*)*-\d+(?:\.\d+)*[a-z]?"  # FR-1, REQ-AUTH-001, FR-2.1, FR-12a
REQUIREMENT = rf"(?:FR|NFR|REQ|US){ID_NUMBER}"
RULE = rf"[A-Z][A-Z0-9]*{ID_NUMBER}"
FENCED = "\u2502"  # put in front of lines inside ``` fences, so "# comment" is no heading and "1. x" no item


def mask_fences(text):
    """The text without HTML comments, and with code blocks marked."""
    text = re.sub(r"<!--.*?-->", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    out, fence = [], None
    for line in text.splitlines():
        m = re.match(r"^\s*(`{3,}|~{3,})", line)
        if fence is None and m:
            fence = m.group(1)
            out.append(FENCED + line)
        elif fence is not None:
            out.append(FENCED + line)
            if m and m.group(1).startswith(fence) and not line.strip().strip(fence[0]):
                fence = None
        else:
            out.append(line)
    return "\n".join(out)


def rfc_files(root):
    """RFCs/RFC-001-Title.md and so on; a template (RFC-000, RFC-TEMPLATE) is not one."""
    return sorted(p for p in (root / "RFCs").glob("RFC-*.md") if re.match(r"RFC-0*[1-9]", p.name) and p.is_file())


def rfc_number(path):
    return re.match(r"RFC-(\d+)", path.name).group(1)


def cited_ids(pattern, text):
    """IDs matching `pattern` in the text. "FR-1 to FR-3" cites FR-2 as well."""
    def spell_out(m):
        head, first, last = m.group(1), m.group(2), m.group(3)
        numbers = range(int(first), min(int(last), int(first) + 200) + 1)
        return " ".join(f"{head}{str(n).zfill(len(first))}" for n in numbers) or m.group(0)
    text = re.sub(r"\b((?:[A-Z][A-Z0-9]*-)+(?:\d+\.)*|F)(\d+)[*`\s]*(?:to|through|-|\u2013|\u2014|\.\.+)[*`\s]*\1(\d+)\b", spell_out, text or "")
    text = re.sub(r"\b((?:[A-Z][A-Z0-9]*-)+(?:\d+\.)*|F)(\d+)(?:\u2013|\.\.+)(\d+)\b", spell_out, text)  # FR-1\u20133; "FR-1-3" could be a name
    return re.findall(rf"\b(?:{pattern})\b", text)


def definition(line, pattern):
    """(ID, indentation, heading level, kind) if the line defines an ID; kind is "heading", "item" or "bold".

    Read as definitions: `- **FR-1**: x`, `1. FR-1 x`, `- [ ] **FR-1**: x`,
    `- [FR-1] x`, `### FR-1: x`, and a paragraph that opens `**FR-1**: x`.
    Not read as one: a table of contents (`- [FR-1: x](#fr-1)`) and `- FR-1 and FR-2 ship in v1`."""
    m = re.match(rf"^(\s*)(?:(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?|(#{{1,6}})\s+)(?!\[[^\]]*\]\()[*_\[]*({pattern})(?![A-Za-z0-9-]|\.\d)"
                 rf"(?!\s*(?:,|/|&|and\b|to\b)\s*[*_]*(?:{pattern}))", line)
    if m:
        return m.group(3), len(m.group(1)), len(m.group(2) or ""), "heading" if m.group(2) else "item"
    m = re.match(rf"^( {{0,3}})(?:\*\*|__)({pattern})(?:(?:\*\*|__)\s*[:.\u2013\u2014-]|[:.]\s*(?:\*\*|__)|:[^*_]+(?:\*\*|__))", line)
    return (m.group(2), len(m.group(1)), 0, "bold") if m else None


def id_definitions(text, pattern):
    """(defined IDs, IDs defined more than once) for IDs matching `pattern`.

    An ID is defined by a heading (`### FR-1: Title`), a list item
    (`- **SEC-3**: ...`, `1. **FR-1** ...`), a paragraph that opens with it, or
    the first column of a table. Documents mix these -- functional requirements
    in a table, non-functional ones as bullets -- so all count. An ID with a
    heading is defined there, and one repeated in another kind of place is a
    reference; repeated among headings, among list items or within one table,
    it is a second definition.
    """
    found, tables = {}, {}
    table_no, in_table = -1, False
    for line in mask_fences(text).splitlines():
        if line.strip().startswith("|"):
            if not in_table:
                table_no, in_table = table_no + 1, True
            m = re.match(rf"^\s*\|\s*\**({pattern})\**\s*\|", line)
            if m:
                per_table = tables.setdefault(m.group(1), {})
                per_table[table_no] = per_table.get(table_no, 0) + 1
            continue
        in_table = False
        place = definition(line, pattern)
        if place:
            kinds = found.setdefault(place[0], {})
            kinds[place[3]] = kinds.get(place[3], 0) + 1
    # A paragraph about FR-1 can open like its definition, so repeated ones do not count.
    duplicated = {i for i, kinds in found.items() if kinds.get("heading", 0) > 1 or "heading" not in kinds and kinds.get("item", 0) > 1}
    duplicated |= {i for i, per in tables.items() if any(n > 1 for n in per.values())}
    return set(found) | set(tables), duplicated


def check_prd(root):
    prd = root / "PRD.md"
    if not prd.exists():
        return set()
    text = read(prd)
    defined, duplicated = id_definitions(text, REQUIREMENT)
    for rid in sorted(duplicated):
        fail(f"PRD.md: requirement {rid} is defined more than once")
    if defined:
        for name in ["PRD.md", "RULES.md", "TEST-STRATEGY.md"] + [f"RFCs/{p.name}" for p in rfc_files(root)]:
            # FEATURES.md has its own check. Reviews and change requests are history and may name what is gone.
            used = set(re.findall(rf"\b{REQUIREMENT}\b", read(root / name))) if (root / name).exists() else set()
            areas = {i.rsplit("-", 1)[0] for i in defined} | {"FR", "NFR", "REQ", "US"}  # "US-EAST-1" is a place
            for rid in sorted((i for i in used - defined if i.rsplit("-", 1)[0] in areas), key=natural):
                fail(f"{name}: cites {rid}, which PRD.md does not define")
    # "### EXP-4: ..." is somebody's requirement. Not following it is fine; passing without a word is not.
    others = {i for i in id_definitions(text, RULE)[0] if not re.fullmatch(rf"{PRD_ID}|(?:Q|OQ|P)-\d+", i)}
    if not defined:
        fail("PRD.md: no requirement IDs, so nothing can be followed -- write each requirement as '- **FR-1**: ...' (NFR-, REQ- and US- work too)"
             + (f"; it has {', '.join(sorted(others, key=natural)[:3])}, a prefix this check does not follow" if others else ""))
    elif others:
        warn(f"PRD.md: {', '.join(sorted(others, key=natural)[:5])}{' and more' if len(others) > 5 else ''} are not followed, only FR-, NFR-, REQ- and US-")
    if "## product type" not in text.lower():
        STEPS.append("PRD.md has no Product Type section (/verify-prd)")
    return defined


# ---------------------------------------------------------- FEATURES.md
def parse_features(text):
    """Return {feature_id: {"priority", "status", "source"}} from FEATURES.md tables."""
    features = {}
    section_priority = None
    for line in text.splitlines():
        if line.startswith("#"):
            p = priority_of(line.lstrip("#").strip())
            if p:
                section_priority = p
    for header, rows, heading in tables(text):
        cols = {h.lower(): i for i, h in enumerate(header)}
        if "id" not in cols:
            continue
        heading_priority = priority_of(heading)
        for row in rows:
            if len(row) <= cols["id"]:
                continue
            fid = re.sub(r"[*`]", "", row[cols["id"]]).strip()
            if not re.fullmatch(r"F\d+", fid):
                continue
            cell = lambda name: row[cols[name]] if name in cols and cols[name] < len(row) else ""
            prio = priority_of(cell("priority")) or heading_priority
            status = cell("status")
            removed = "[REMOVED]" in " ".join(row)
            if fid in features:
                fail(f"FEATURES.md: duplicate feature ID {fid}")
                continue
            features[fid] = {
                "priority": prio,
                "status": "removed" if removed else status.lower(),
                "source": cell("source"),
                "row": " | ".join(row),
            }
    # Old-style files group features under '## Must Have' headings; tables() already
    # carries the nearest heading, but a category heading can sit in between.
    if section_priority and any(f["priority"] is None for f in features.values()):
        current = None
        for line in text.splitlines():
            if line.startswith("#"):
                current = priority_of(line.lstrip("#").strip()) or current
            m = re.match(r"^\s*\|\s*\**(F\d+)\**\s*\|", line)
            if m and m.group(1) in features and features[m.group(1)]["priority"] is None:
                features[m.group(1)]["priority"] = current
    return features


def check_features(root, prd_ids):
    path = root / "FEATURES.md"
    if not path.exists():
        return {}
    text = read(path)
    features = parse_features(text)
    if not features:
        fail("FEATURES.md: no feature tables with an ID column found")
        return {}
    for fid, f in sorted(features.items(), key=lambda kv: int(kv[0][1:])):
        if f["priority"] is None and f["status"] != "removed":
            fail(f"FEATURES.md: {fid} has no MoSCoW priority")
    mentioned = set(re.findall(rf"\b{REQUIREMENT}\b", text))
    for rid in sorted(mentioned - prd_ids) if prd_ids else []:
        fail(f"FEATURES.md: cites {rid}, which PRD.md does not define")
    # Coverage counts feature rows only. A summary table listing every requirement
    # would otherwise make each one look covered, and a removed feature covers nothing.
    cited = set()
    for f in features.values():
        if f["status"] != "removed":
            cited |= set(cited_ids(REQUIREMENT, f["row"]))
    if prd_ids:
        rules_text = read(root / "RULES.md") if (root / "RULES.md").exists() else ""
        # FEATURES.md can hand an NFR to the rules before RULES.md exists, on a line
        # such as "NFR-3, NFR-7: carried by RULES.md".
        handed_to_rules = set()
        for line in text.splitlines():
            if "RULES.md" in line and not line.lstrip().startswith("|"):
                handed_to_rules |= set(re.findall(rf"\bNFR{ID_NUMBER}\b", line))
        for rid in sorted(prd_ids - cited, key=natural):
            if rid.startswith("NFR") and (re.search(rf"\b{re.escape(rid)}\b", rules_text) or rid in handed_to_rules):
                continue  # non-functional requirements are often carried by rules instead
            fail(f"{rid} (PRD.md) is not covered by any feature -- add one, or list it as Won't Have")
    return features


# -------------------------------------------------------------- RULES.md
def check_rules(root):
    path = root / "RULES.md"
    if not path.exists():
        return set()
    ids, duplicated = id_definitions(read(path), RULE)
    for rid in sorted(duplicated):
        fail(f"RULES.md: rule {rid} is defined more than once")
    for rid in sorted((i for i in ids if i.split("-")[0] in RESERVED), key=natural):
        fail(f"RULES.md: rule {rid} uses {rid.split('-')[0]}-, which already means something else here -- give it another prefix")
    ids = {i for i in ids if i.split("-")[0] not in RESERVED}
    if not ids:
        warn("RULES.md: rules have no IDs, so RFCs, reviews and change requests cannot cite them")
    return ids


# ------------------------------------------------------------------ RFCs
def field(text, *names):
    """The value of a line such as '**Requirements**: FR-1, FR-2', with the lines it is wrapped
    onto or the list below it: an ID left behind there would be one nobody follows."""
    lines = mask_fences(text).splitlines()
    for name in names:
        for i, line in enumerate(lines):
            m = re.match(rf"^\s*(?:[-*+]\s+)?[*_]*{name}[*_]*\s*:[*_]*\s*(.*)$", line, re.I)
            if not m:
                continue
            value = [m.group(1)]
            for more in lines[i + 1:] if not re.match(r"\W*(?:none|n/a)\b", value[0], re.I) else []:
                is_list = not value[0].strip() and re.match(r"^\s*[-*+]\s", more)
                if not more.strip() and len(value) == 1 and not value[0].strip():
                    continue  # a blank line between the label and its list
                own_line = re.match(r"^(?:\s*[-*+]\s|#|\s*\||\s*[*_]*[^\W\d][\w ]{0,30}[*_]*:)", more)
                if not is_list and (not more.strip() or own_line or more.startswith(FENCED)):
                    break
                value.append(more)
            # "FR-1, 2 and 3" on such a line means three requirements.
            return re.sub(rf"\b((?:[A-Z][A-Z0-9]*-)+)(\d+(?:\.\d+)*)((?:\s*(?:,|/|&|and\b|,\s*and\b)\s*\d+(?:\.\d+)*\b(?!-\w))+)",
                          lambda m: f"{m.group(1)}{m.group(2)} " + " ".join(m.group(1) + (n.zfill(len(m.group(2))) if m.group(2)[0] == "0" else n) for n in re.findall(r"[\d.]*\d", m.group(3))), " ".join(value).strip())
    return None


DEPENDS = ("Depends on", "Builds upon", "Predecessors")


def check_rfcs(root, features, rule_ids):
    if not (root / "RFCs").is_dir():
        return {}  # not split into RFCs yet
    rfcs = {}
    # One RFC that states its predecessors makes silence in the others a gap; none doing so is a choice.
    any_deps = any(field(read(p), *DEPENDS) is not None for p in rfc_files(root))
    for path in rfc_files(root):
        num = rfc_number(path)
        if num in rfcs:
            fail(f"RFCs/: two files claim RFC-{num}")
        text = read(path)
        feat_line = field(text, "Features")
        dep_line = field(text, *DEPENDS)
        rules_line = field(text, "Rules")
        if feat_line is None and (root / "FEATURES.md").exists():
            fail(f"{path.name}: no '**Features**:' line, so its coverage cannot be traced")
        if dep_line is None and any_deps and (root / "FEATURES.md").exists():
            fail(f"{path.name}: no '**Depends on**:' line, so its predecessors are undeclared")
        rfcs[num] = {
            "file": path.name,
            "features": set(cited_ids(r"F\d+", feat_line)),
            "deps": {i[4:] for i in cited_ids(r"RFC-\d+", dep_line)},
            "rules": {i for i in cited_ids(RULE, rules_line) if not i.startswith("RFC-")},
        }
    for num, r in sorted(rfcs.items()):
        for fid in sorted(r["features"] - set(features)) if features else []:
            fail(f"{r['file']}: cites {fid}, which FEATURES.md does not define")
        for dep in sorted(r["deps"]):
            if dep not in rfcs:
                fail(f"{r['file']}: depends on RFC-{dep}, which does not exist")
            elif int(dep) >= int(num):
                fail(f"{r['file']}: depends on RFC-{dep}, which is not lower-numbered -- numbering must be a valid implementation order")
        # Only tokens with a prefix RULES.md uses are rule IDs: "SHA-256" or
        # "UTF-8" on a Rules line is prose, not a citation of a missing rule.
        prefixes = {rid.rsplit("-", 1)[0] for rid in rule_ids}
        for rid in sorted(r["rules"] - rule_ids) if rule_ids else []:
            if rid.rsplit("-", 1)[0] in prefixes:
                fail(f"{r['file']}: cites rule {rid}, which RULES.md does not define")
    owners = {}
    for num, r in rfcs.items():
        for fid in r["features"]:
            owners.setdefault(fid, []).append(num)
    for fid, f in sorted(features.items(), key=lambda kv: int(kv[0][1:])):
        if f["status"] in ("removed",) or f["priority"] == "Won't" or "implemented" in f["status"]:
            continue
        if fid not in owners:
            if f["priority"] == "Must":
                fail(f"{fid} (Must have) is not assigned to any RFC")
            elif rfcs:
                warn(f"{fid} ({f['priority']} have) is not assigned to any RFC -- fine if RFCS.md defers it")
        elif len(owners[fid]) > 1:
            warn(f"{fid} is split across {', '.join('RFC-' + n for n in sorted(owners[fid]))}")
    return rfcs


# --------------------------------------------- RFCS.md, reviews, other files
def open_blockers(text):
    """RFC numbers with an open follow-up: '- **(blocking)** RFC-003: ...'."""
    m = re.search(r"^##\s+Follow-ups\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S | re.I)
    entries = re.split(r"\n(?=\s*(?:[-*]|\d+\.)\s)", m.group(1)) if m else []
    return {n for e in entries if "(blocking)" in e.lower() and not re.search(r"\[(?:CLOSED|WONTFIX)", e, re.I) for n in re.findall(r"RFC-(\d+)", e)[:1]}


def open_high_conflicts(text, unread=None):
    """Entries under '## Open conflicts' written as '**C1** (High, open): ...'.
    Returns (id, set of RFC numbers the entry names) for each open High one, and
    adds the entries about an RFC that are written another way to `unread`."""
    m = re.search(r"^##\s+Open conflicts\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S | re.I)
    if not m:
        return []
    found = []
    for entry in re.split(r"\n(?=(?:[-*]|\d+\.)\s)", m.group(1)):
        head = re.search(r"\*\*(C\d+)\*\*\s*\(([^)]*)\)", entry)
        if not head:
            if unread is not None and re.match(r"(?:[-*]|\d+\.)\s", entry) and re.search(r"RFC-\d", entry):
                unread.append(entry)
            continue
        words = set(re.findall(r"[a-z]+", head.group(2).lower()))
        if "high" in words and "open" in words:
            found.append((head.group(1), set(re.findall(r"RFC-(\d+)", entry))))
    return found


def check_index(root, rfcs):
    if not rfcs:
        return
    for name, command in (("FEATURES.md", "/extract-features"), ("RULES.md", "/generate-rules"), ("TEST-STRATEGY.md", "/test-strategy")):
        if not (root / name).exists():
            STEPS.append(f"no {name} ({command})")
    index = root / "RFCS.md"
    if not index.exists():
        fail("RFCs exist but the RFCS.md index does not")
        return
    text = read(index)
    listed = set(re.findall(r"RFC-(\d+)", text))
    # The index is the tables; prose and Open conflicts may name an RFC that is
    # only planned, so only a table row claims that an RFC file exists.
    in_tables = {n for _, rows, _ in tables(text) for row in rows for n in re.findall(r"RFC-(\d+)", row[0] if row else "")}
    for num in sorted(set(rfcs) - listed):
        fail(f"RFCS.md does not list RFC-{num}")
    statuses = rfc_statuses(text)
    for num in sorted((in_tables or listed) - set(rfcs)):
        if statuses.get(num, "").startswith(DROPPED):
            continue  # dropped, and its file with it
        planned = statuses.get(num, "").startswith(UNBUILT) and not (root / "FEATURES.md").exists()
        (warn if planned else fail)(f"RFCS.md lists RFC-{num}, which has no file in RFCs/")
    # Status column: Implemented / Reviewed must be backed by a review record.
    unreviewed, unread, blockers = [], [], open_blockers(text)
    conflicts = open_high_conflicts(text, unread)
    if unread:
        warn(f"RFCS.md: {len(unread)} of the entries under Open conflicts do not say how serious they are or whether they are open, so nothing here knows"
             " -- write them as '**C1** (High, open): RFC-003 ...'")
    disagree = {}
    cells = list(status_cells(text, disagree))
    for num, (best, other) in sorted(disagree.items()):
        warn(f"RFCS.md gives RFC-{num} two statuses, '{best}' and '{other}', in different tables; '{best}' counts -- keep the status in one table")
    for num, cell in cells:
        status = status_of(cell)
        if status and not status.startswith(BUILT + UNFINISHED + UNBUILT):
            warn(f"RFCS.md gives RFC-{num} the status '{cell}', which nothing here knows, so it counts as built"
                 " -- use Not started, In progress, Implemented, Changes requested, Spec changed or Reviewed")
        review = root / "reviews" / f"REVIEW-RFC-{num}.md"
        blocked = num in blockers
        if status.startswith("reviewed") and blocked:
            fail(f"RFCS.md marks RFC-{num} as Reviewed while a (blocking) follow-up against it is still open")
        if ("review" in status or "changes requested" in status) and not review.parent.is_dir():
            unreviewed.append(f"RFC-{num}")  # reviewed somewhere else, or not with these prompts
        elif ("review" in status or "changes requested" in status and not blocked) and not review.exists():
            fail(f"RFCS.md marks RFC-{num} as {cell}, but {review.relative_to(root).as_posix()} does not exist")
        elif "implemented" in status and not review.exists():
            unreviewed.append(f"RFC-{num}")
        elif status.startswith("reviewed") and review.exists():
            # The last round decides: an RFC marked Reviewed whose latest
            # review still has blocking issues was never re-reviewed.
            verdicts = re.findall(r"overall verdict\W*(pass|needs work|fail)", read(review), re.I)
            if verdicts and verdicts[-1].lower() != "pass":
                fail(f"RFCS.md marks RFC-{num} as Reviewed, but the last verdict in {review.relative_to(root).as_posix()} is {verdicts[-1].upper()}")
            for c in conflicts:
                if num in c[1]:
                    fail(f"RFCS.md marks RFC-{num} as Reviewed while High conflict {c[0]} that touches it is still open")
    if unreviewed:
        STEPS.append(f"no review record for {', '.join(unreviewed)} (/review-rfc)")
    if not (root / "PRD-REVIEW.md").exists():
        STEPS.append("no PRD-REVIEW.md (/verify-prd)")


# ------------------------------------- what was written against what (trace-lock.json)
LOCK_NAME = "trace-lock.json"
READER = 1  # raise it when a release reads the same documents into other wordings, so that old locks are told apart
RESERVED = {"FR", "NFR", "REQ", "US", "RFC", "CODE", "TESTS"}  # prefixes a rule cannot use
NODE = rf"[FGD]\d+|{RULE}"
CRITERION = r"\d+(?:\.\d+)*[a-z]?"
ALL = "all"  # stands for the criteria of an RFC that does not number them
REST = "rest"  # stands for what else its criteria section says, between or below the numbered ones
PRD_ID = REQUIREMENT + r"|[GD]-?\d+"  # goals and decisions are optional, so only links use them
BUILT = ("implemented", "reviewed", "done", "shipped", "released", "complete", "merged")
DROPPED = ("deferred", "dropped", "removed", "rejected", "superseded", "withdrawn", "cancelled", "canceled")
UNBUILT = ("not started", "draft", "proposed", "planned", "todo", "to do", "to-do", "backlog") + DROPPED
UNFINISHED = ("in progress", "changes requested", "spec changed")
PROGRESS = rf"(?:{'|'.join(BUILT + UNFINISHED + UNBUILT)}|open|closed|pass|fail|ok|yes|no|n/a|tbd|wip|blocked|[^\x00-\x7f])|$"  # what a cell that tracks work says
SKIP_DIRS = {"node_modules", "vendor", "dist", "build", "target", "coverage", "venv", "__pycache__"}


WORDING = {}  # fingerprint -> wording, for everything build_links saw


def fingerprint(text, keep=True):
    """Hash of the wording. Emphasis, backticks, line wrapping, list markers, checkboxes
    and heading levels do not count: a formatter changes those in every line at once."""
    lines = [re.sub(r"^\s*(?:[-*+]\s+)?(?:\[[ xX]\]\s+)?(?:#{1,6}\s+)?", "", line) for line in text.replace(FENCED, "").splitlines()]
    # How wide a table is drawn does not count either.
    lines = [re.sub(r"\s*\|\s*", " | ", line).strip() if line.lstrip().startswith("|") else line for line in lines if not is_ruler(line)]
    # The 2 of "2. **FR-1**: ..." moves when an item is put in above it; FR-1 does not.
    lines = [re.sub(rf"^\s*\d+[.)]\s+(?=[*_\[]*(?:{NODE})\b)", "", line) for line in lines]
    plain = unicodedata.normalize("NFC", " ".join(lines)).replace("`", "")
    # Emphasis only: the star in "*.csv" or "2 * 3" is part of the requirement.
    plain = re.sub(r"(?<![\w*])(\*+)([^*\s](?:[^*]*[^*\s])?)\1(?![\w*])", r"\2", plain)
    plain = " ".join(re.sub(r"(?<!\w)(_+)([^_\s](?:[^_]*[^_\s])?)\1(?!\w)", r"\2", plain).split())
    mark = hashlib.sha256(plain.encode("utf-8")).hexdigest()[:12]
    if keep:
        WORDING[mark] = plain
    return mark


def was_and_now(old, new, longest=400):
    """The parts of two wordings that differ, each with a few words around it. Two edits
    far apart are both shown: a harmless one must not stand in front of the other."""
    a, b, glue, around = old.split(), new.split(), " ", 6
    if len(old) + len(new) > 20 * len(a + b):
        a, b, glue, around = old, new, "", 30  # Chinese and Japanese put no spaces between words
    groups = list(difflib.SequenceMatcher(None, a, b, autojunk=False).get_grouped_opcodes(around))

    def cut(parts, lo, hi):
        shown = []
        for group in groups:
            piece = glue.join(parts[group[0][lo]:group[-1][hi]])
            shown.append(piece[:longest].rstrip() + " ..." if longest and len(piece) > longest else piece)
        text = " ... ".join(shown)
        return ("... " if groups and groups[0][0][lo] else "") + text + (" ..." if groups and groups[-1][-1][hi] < len(parts) else "")
    return cut(a, 1, 2), cut(b, 3, 4)


def id_texts(text, pattern):
    """{ID: its full wording}. A list item runs to the next item at its own
    indentation or the next heading, a heading to the next heading of its level,
    a table definition to the end of its row."""
    lines = mask_fences(text).splitlines()
    headings, others, bold, tracked = {}, {}, {}, {}
    columns = []
    for i, line in enumerate(lines):
        if line.strip().startswith("|"):
            columns = columns or [c.lower() for c in split_row(line)]
            m = re.match(rf"^\s*\|\s*\**({pattern})\**\s*\|", line)
            if m:
                cells = lasting_cells(columns, split_row(line))
                # A row that only tracks an ID ("| FR-4 | RFC-004 | tested |") is no wording of it.
                (others if "|" in cells else tracked).setdefault(m.group(1), []).append(cells)
            continue
        columns = []
        found = definition(line, pattern)
        if not found:
            continue
        node, indent, level, kind = found
        # "**FR-1: Title**" or "- **FR-1**: Title" with the requirement itself in the
        # paragraphs below. A full sentence stands alone: what follows is about the list.
        own = re.sub(r"[*_\[\]:]", " ", line.split(node, 1)[1]).strip()
        title_only = kind == "bold" or not own.endswith(".") and len(own.split()) <= 4
        end = i + 1
        while end < len(lines):
            nxt = lines[end]
            heading = re.match(r"^(#{1,6})\s", nxt)
            if heading and (not level or len(heading.group(1)) <= level):
                break
            if not level and nxt.strip() and not nxt.startswith(FENCED):
                depth = len(nxt) - len(nxt.lstrip())
                starts_item = re.match(r"^\s*(?:[-*+]|\d+[.)])\s", nxt) and kind == "item"
                after_gap = not lines[end - 1].strip() and (not title_only or nxt.rstrip().endswith(":") or nxt.startswith("|"))
                if after_gap and nxt.startswith("|"):
                    # A table of IDs is an index of the requirements; any other one says what this requirement asks for.
                    rows = itertools.takewhile(lambda row: row.startswith("|"), lines[end:])
                    after_gap = any(re.match(rf"^\|\s*\**(?:{RULE})\**\s*\|", row) for row in rows)
                if depth <= indent and (starts_item or after_gap or definition(nxt, pattern)):
                    break
            end += 1
        {"heading": headings, "item": others, "bold": bold}[kind].setdefault(node, []).append((i, end))
    # FR-2.1 below FR-2 has its own wording; whoever cites one of them is linked to the other as well.
    children = {node: [span for places in (headings, others, bold) for n, spans in places.items() if n.startswith(node + ".") for span in spans if isinstance(span, tuple)]
                for node in {**headings, **others, **bold}}
    for places in (headings, others, bold):
        for node, spans in places.items():
            places[node] = [span if isinstance(span, str) else
                            "\n".join(lines[j] for j in range(*span) if not any(a <= j < b for a, b in children[node])) for span in spans]
    # An ID can stand in a heading, a summary table and a list, and which of them holds
    # the requirement cannot be told, so all count. A paragraph that opens with the ID is
    # the exception: next to a heading for it, "**FR-1**: legal wants this" is a remark.
    texts = {n: "\n".join(headings.get(n, []) + others.get(n, []) + (bold.get(n, []) if n not in headings else []))
             for n in {**headings, **others, **bold}}
    return {**{n: "\n".join(rows) for n, rows in tracked.items()}, **texts}


# Columns that change as work proceeds and say nothing about what to build.
PROGRESS_COLUMNS = {"status", "state", "owner", "assignee", "estimate", "effort", "points", "complexity", "sprint", "milestone", "release",
                    "due", "date", "progress", "issue", "ticket", "jira", "link", "pr", "file", "files", "rfc", "rfcs", "tested", "verified", "covered by"}


def lasting_cells(names, row):
    """The cells of a table row that hold wording. Empty ones do not count, so adding a column changes nothing."""
    names = names + [""] * (len(row) - len(names))  # an unescaped | inside a cell gives a row more cells than the header
    return " | ".join(c for n, c in zip(names, row) if c and re.sub(r"[*_`]", "", n).strip() not in PROGRESS_COLUMNS)


def feature_texts(text):
    """{feature ID: the wording in its row}."""
    found = {}
    for header, rows, _ in tables(text):
        names = [h.lower() for h in header]
        if "id" not in names:
            continue
        for row in rows:
            fid = re.sub(r"[*`]", "", row[names.index("id")]).strip() if len(row) > names.index("id") else ""
            if re.fullmatch(r"F\d+", fid):
                found.setdefault(fid, lasting_cells(names, row))
    return found


# The languages this repository's README is translated into.
CRITERIA_HEADINGS = (r"(?:acceptance|success) criteria\b|kabul (?:kriterleri|ölçütleri)|criterios de (?:aceptación|éxito)|"
                     r"acceptance tests\b|akzeptanzkriterien|crit[èe]res d.acceptation|crit[ée]rios de aceita[çc][ãa]o|受け?入れ?(?:基準|条件)|验收(?:标准|条件)|(?:인수|수용|수락) (?:기준|조건)")


def criteria_section(text):
    """The lines of every '## Acceptance criteria' section, or None without one."""
    lines, found, end = mask_fences(text).splitlines(), None, 0
    for i, line in enumerate(lines):
        m = re.match(rf"^(#{{2,4}})\s+(?:\d+(?:\.\d+)*[.)]?\s+)?[*_]*(?:{CRITERIA_HEADINGS})", line, re.I)
        if m and i >= end:
            end = next((j for j in range(i + 1, len(lines)) if re.match(rf"^#{{1,{len(m.group(1))}}}\s", lines[j])), len(lines))
            found = (found or []) + lines[i + 1:end] + [""]
    return found


CRITERIA_COLUMN = r"#|no\.?|nr\.?|number|id|acs?|criteri(?:on|a)(?: (?:#|no\.?|id|number))?"  # above the numbers of a table of criteria


def rfc_criteria(text, repeated=None):
    """{criterion number: wording} from the '## Acceptance criteria' section.

    Read as criteria: `1. x`, `**1.** x`, `- **AC-1**: x`, `- [ ] 1. x`, and a
    table whose first column holds the number. A number used twice is added to
    `repeated`; both wordings count. What belongs to no number -- "The file must
    be UTF-8", a bullet under "### Edge cases" -- is kept under REST."""
    criteria, current, base, gap, rest = {}, None, None, False, []
    section = criteria_section(text) or []

    def add(number, wording):
        if number in criteria:
            if repeated is not None:
                repeated.append(number)
            wording = criteria[number] + "\n" + wording
        criteria[number] = wording

    columns, of_criteria, listed, bullet = [], False, False, None
    for i, line in enumerate(section):
        if not line.startswith("|"):
            columns = []
        elif is_separator(line):
            continue
        elif not columns:
            columns = [re.sub(r"[*_`]", "", c).strip().lower() for c in split_row(line)]
            # Below a list, a table with numbers in front is an example that belongs to the list, unless it says "Criterion".
            of_criteria = any(re.search(r"\bcriteri|^acs?$", c) for c in columns) or not listed and (bool(re.fullmatch(CRITERIA_COLUMN, columns[0])) or base is None)
            if of_criteria and is_separator((section + [""])[i + 1]) and re.fullmatch(CRITERIA_COLUMN, columns[0]):
                continue
        elif of_criteria and re.fullmatch(CRITERIA_COLUMN, columns[0]) and re.fullmatch(rf"[*_]*(?:AC|Criterion)?[-\s#]*{CRITERION}[*_.]*", split_row(line)[0], re.I):
            # Only a table of criteria has columns that track work, and even there "Status | 404" is the requirement.
            cells = split_row(line)
            names = ["" if n in ("status", "state") and not re.match(PROGRESS, status_of(c)) else n for n, c in itertools.zip_longest(columns, cells, fillvalue="")]
            line = f"| {cells[0]} | {lasting_cells([''] + names[1:], [''] + cells[1:])} |"
        if line.startswith(FENCED):
            if current:
                criteria[current] += "\n" + line
            else:
                rest.append(line)
            continue
        if not line.strip():
            gap = True
            continue
        indent = len(line) - len(line.lstrip())
        row = of_criteria and columns and re.match(rf"^\s*\|\s*[*_]*(?:AC|Criterion)?[-\s#]*({CRITERION})[*_.]*\s*\|(.*)", line, re.I)
        item = row or re.match(rf"^\s*(?:[-*+]\s+)?(?:\[[ xX]\]\s+)?(?:[*_]*(?:AC|Criterion)[-\s#]*({CRITERION})\b[*_.):\s]*|"
                               rf"[*_]*({CRITERION})(?:[*_]*[.):][*_]*|\*\*|__)\s+)(.*)", line, re.I)
        if not line.startswith(("|", "#")) and re.match(r"\s*(?:[-*+]|\d+[.)])\s", line):
            listed = True
            if not item and bullet is None:
                bullet = indent
        if item and not row and base is None and bullet is not None and indent > bullet:
            item = None  # numbered steps below a bullet are part of that bullet
        if item and (base is None or indent == base):
            current = next(g for g in item.groups()[:-1] if g)
            base = indent
            add(current, item.groups()[-1])
        elif line.startswith("#") or (indent <= (base or 0) and (gap or line.startswith("**"))):
            current = None  # a sub-heading or paragraph between criteria belongs to none of them
            rest.append(line)
        elif current:
            criteria[current] += "\n" + line
        elif line.startswith("#"):
            rest.append(line)
        elif not is_separator(line):
            rest.append(line)
        gap = False
    if not criteria:
        # Bullets or checkboxes without numbers: nothing can cite one, but an edit can still be seen.
        whole = "\n".join(line for line in section if line.strip())
        return {ALL: whole} if whole else {}
    if rest:
        criteria[REST] = "\n".join(rest)
    return criteria


def planned_criteria(text):
    """{RFC number: criteria its TEST-STRATEGY.md section has a row for}, reading
    first cells such as `7`, `AC 7: title`, `4a`, `1, 2` and `3-5`."""
    planned = {}
    for m in re.finditer(r"^(#{2,3})\s[^\n]*?\bRFC-(\d+)\b[^\n]*$(.*?)(?=^##\s|^###\s[^\n]*\bRFC-\d|\Z)", text, re.M | re.S):
        for header, rows, _ in tables(m.group(3)):
            if not header or "criteri" not in header[0].lower():
                continue
            found = planned.setdefault(m.group(2), set())
            for row in rows:
                cell = re.sub(r"[*`]", "", row[0])
                lead = re.match(r"\s*(?:(?:ACs?|criteri(?:on|a))\s*)?((?:#?\d+(?:\.\d+)*[a-z]?\s*(?:,|-|\u2013|to|and|&|/)?\s*(?:AC\s*)?)+)", cell, re.I)
                if not lead:
                    continue
                for head, a, b in re.findall(r"((?:\d+\.)*)(\d+[a-z]?)(?:\s*(?:-|\u2013|to)\s*(?:\1)(\d+))?", lead.group(1)):
                    found.add(head + a)
                    if b and a.isdigit():
                        found |= {f"{head}{n}" for n in range(int(a), min(int(b), int(a) + 200) + 1)}
    return planned


def requirements_section(text):
    m = re.search(r"^(#{2,4})\s+(?:\w+\s+)?requirements?\b[^\n]*$(.*?)(?=^#{1,4}\s|\Z)", mask_fences(text), re.M | re.S | re.I)
    return m.group(2) if m else ""


def check_followed(root, links, requirements):
    """An RFC written a little differently must not look like one that is up to date:
    whatever this script cannot follow in a built RFC is a failure, not a pass."""
    index = root / "RFCS.md"
    statuses, unnumbered = rfc_statuses(read(index)) if index.exists() else {}, []
    for path in rfc_files(root):
        text, repeated, num = read(path), [], rfc_number(path)
        status = statuses.get(num)
        found = rfc_criteria(text, repeated)
        for n in sorted(set(repeated), key=natural):
            fail(f"{path.name}: two criteria are numbered {n} -- tests and reviews cite them by number, so number them once through the whole RFC")
        if index.exists() and not status:
            fail(f"RFCS.md gives RFC-{num} no Status, so nothing here knows whether it is built -- fill in the Status column of a table with the columns RFC and Status")
        if status and status.startswith(DROPPED):
            continue
        say = fail if status and is_built(status) else warn
        if any(msg.startswith(f"RFC-{num} had numbered acceptance criteria") for msg in FAILS):
            pass  # said already, with what they were
        elif criteria_section(text) is None:
            say(f"{path.name}: no '## Acceptance criteria' section, so changes to what it asks for cannot be seen")
        elif not found:
            say(f"{path.name}: its '## Acceptance criteria' section is empty")
        elif ALL in found:
            unnumbered.append(f"RFC-{num}")
        says_none = any(re.fullmatch(r"\W*(?:none|n/a)\b.*|\W+", field(text, name) or "", re.I) for name in ("Requirements?", "Features"))
        if not says_none and not any(not up.startswith("RFC-") for up in links.get(f"RFC-{num}", {})):
            say(f"{path.name}: cites no requirement, feature or rule that is defined, so a change to one cannot reach it"
                " -- add a line such as '**Requirements**: FR-1, FR-2', or '**Requirements**: none'")
        head = "\n".join(line for line in re.split(r"^##\s", mask_fences(text), flags=re.M)[0].splitlines() if not re.search(r"\b(?:not|no|without|out of scope|non-goals?|except)\b", line, re.I))
        loose = {i for i in cited_ids(REQUIREMENT, head) if i in requirements and i not in links.get(f"RFC-{num}", {})}
        if loose:
            warn(f"{path.name}: names {', '.join(sorted(loose, key=natural))} above its first section, but not on a line this check reads, so a change to it goes unnoticed"
                 " -- put what the RFC builds on a line such as '**Requirements**: FR-1, FR-2'")
    if unnumbered:
        warn(f"the acceptance criteria of {', '.join(unnumbered)} have no numbers, so they are followed as one block and no test can name one (expected: '1. ...')")


def check_test_plan(root, criteria):
    path = root / "TEST-STRATEGY.md"
    if not path.exists():
        return
    plan = planned_criteria(read(path))
    unplanned = [f"RFC-{n}" for n in sorted(criteria) if criteria[n] and n not in plan]
    if plan and unplanned:
        STEPS.append(f"TEST-STRATEGY.md plans nothing for {', '.join(unplanned)} (/test-strategy)")
    for num, planned in sorted(plan.items()):
        live = [n for n, c in criteria.get(num, {}).items() if n not in (ALL, REST) and "(removed)" not in c.lower()]
        missing = [n for n in live if n not in planned]
        if live and missing:
            fail(f"TEST-STRATEGY.md has no row for RFC-{num} criteria {', '.join(missing)} -- rerun /test-strategy for it")
        if criteria.get(num) and ALL not in criteria[num]:
            for n in sorted(planned - set(criteria[num]), key=natural):
                fail(f"TEST-STRATEGY.md plans a test for RFC-{num} criterion {n}, which does not exist")


def status_of(cell):
    """The Status without emphasis or an emoji in front: "✅ **Reviewed**" is reviewed."""
    plain = re.sub(r"[*`_]", "", cell).strip().lower()
    return re.sub(r"^[^a-z]+", "", plain) or ("" if plain.isascii() or plain in "\u2013\u2014" else plain)  # "✅" alone says something too


def is_built(status):
    """An unknown status such as "Shipped" counts as built: the other guess would switch the check off."""
    return bool(status) and not status.startswith(UNFINISHED + UNBUILT)


def status_cells(index, disagree=None):
    """(RFC number, Status cell as written) for each RFC in the tables of RFCS.md.

    A roadmap or a risk table can name an RFC as well, so rows about "RFC-001" come before rows
    about "RFC-001 follow-up". Where two of the same kind differ, the one that says more is built counts: believing "Planned" would switch the check off. Those RFCs are
    added to `disagree`."""
    found = {}
    for header, rows, _ in tables(mask_fences(index)):
        column = next((i for i, h in enumerate(header) if re.sub(r"[*_`]", "", h).strip().lower() in ("status", "state")), None)
        for row in rows if column is not None else []:
            m = next(filter(None, (re.match(r"[\[*_`]*RFC-(\d+)", c) for c in row[:2])), None)
            if m and column < len(row) and status_of(row[column]):
                exact = any(re.fullmatch(r"[\[*_`]*RFC-\d+[*_`]*(?:\]\([^)]*\))?[*_`]*", c) for c in row[:2])
                found.setdefault(m.group(1), ([], []))[0 if exact else 1].append(row[column])

    def built(cell):
        status = status_of(cell)
        return 3 if status.startswith(BUILT) else 2 if status.startswith(UNFINISHED) else 0 if status.startswith(UNBUILT) else 1
    for num, (exactly, otherwise) in found.items():
        cells = exactly or otherwise
        best = max(cells, key=built)
        known = {status_of(c) for c in cells if built(c) != 1}
        if disagree is not None and len(known) > 1:
            disagree[num] = (best, next(c for c in cells if status_of(c) != status_of(best) and built(c) != 1))
        yield num, best


def rfc_statuses(index):
    return {num: status_of(cell) for num, cell in status_cells(index)}


def natural(node):
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", node)]


def build_links(root):
    """{consumer: {what it relies on: fingerprint}} for the project as it is now."""
    def text_of(name):
        return read(root / name) if (root / name).exists() else ""

    prd = id_texts(text_of("PRD.md"), PRD_ID)
    rules = {i: t for i, t in id_texts(text_of("RULES.md"), RULE).items() if i.split("-")[0] not in RESERVED}
    features = feature_texts(text_of("FEATURES.md"))
    links, specs = {}, {}

    def link(consumer, ids, source):
        ids = set(ids)
        family = {i for i in source if source is prd and "-" in i and any(i.startswith(c + ".") or c.startswith(i + ".") for c in ids)}
        found = {i: fingerprint(source[i], keep=source is not specs) for i in sorted(ids | family, key=natural) if i in source}
        if found:
            links.setdefault(consumer, {}).update(found)

    for fid, row in features.items():
        link(fid, cited_ids(PRD_ID, row), prd)
    for rid, wording in rules.items():
        link(rid, cited_ids(PRD_ID, wording), prd)
    rfcs = {}
    for path in rfc_files(root):
        rfcs.setdefault(rfc_number(path), read(path))
    criteria = {num: rfc_criteria(text) for num, text in rfcs.items()}
    specs.update({f"RFC-{num}": "\n".join(f"{n}. {c}" for n, c in crit.items()) for num, crit in criteria.items() if crit})
    statuses = rfc_statuses(text_of("RFCS.md"))
    for num, text in rfcs.items():
        name = f"RFC-{num}"
        # The header lines are often shorter than what the criteria rely on, so an ID
        # cited in a criterion counts too. Prose elsewhere may only mention an ID.
        body = "\n".join(criteria[num].values())
        implements = " ".join(re.findall(r"^\W*(?:this rfc )?(?:implements|satisfies|covers)\s.*(?:\n(?![ \t]*$|#|\|).+)*", text, re.M | re.I))
        link(name, cited_ids(r"F\d+", f"{field(text, 'Features')} {body}"), features)
        link(name, cited_ids(RULE, f"{field(text, 'Rules')} {body}"), rules)
        link(name, cited_ids(PRD_ID, f"{field(text, 'Requirements?', 'Implements', 'Satisfies')} {requirements_section(text)} {implements} {body}"), prd)
        link(name, cited_ids(r"RFC-\d+", field(text, *DEPENDS)), specs)
        # In progress and Changes requested count too: that code exists, and a criterion
        # reworded under it is as easy to miss. check_links only fails on finished RFCs.
        if not (statuses.get(num) or "not started").startswith(UNBUILT):
            link(f"CODE-{num}", [f"{name}#{n}" for n in criteria[num]],
                 {f"{name}#{n}": c for n, c in criteria[num].items()})
    for num, planned in planned_criteria(text_of("TEST-STRATEGY.md")).items():
        link(f"TESTS-{num}", [f"RFC-{num}#{n}" for n in sorted(planned, key=natural)],
             {f"RFC-{num}#{n}": c for n, c in criteria.get(num, {}).items()})
    finished = {f"CODE-{num}" for num, status in statuses.items() if is_built(status)}
    return links, criteria, finished


def downstream(links, start, past_rfcs=True):
    """Every consumer of `start`, direct or through another, in link order. Almost every
    RFC builds on an earlier one, so past_rfcs=False stops there to keep the list short."""
    if CONSUMERS.get("of") is not links:
        CONSUMERS.clear()
        CONSUMERS["of"] = links
        for consumer in sorted(links, key=natural):
            for node in dict.fromkeys(n for up in links[consumer] for n in (up, up.split("#")[0])):
                CONSUMERS.setdefault(node, []).append(consumer)
    seen, queue = [], [start]
    while queue:
        node = queue.pop(0)
        for consumer in CONSUMERS.get(node, []):
            if node.startswith("RFC-") and consumer.startswith("RFC-") and not past_rfcs:
                continue
            if consumer not in seen and consumer != start:
                seen.append(consumer)
                queue.append(consumer)
    return seen


CONSUMERS = {}  # node -> who relies on it, filled by downstream()
TESTS_DIR = None  # --tests


def test_tags(root):
    """{(RFC number, criterion): ["path:line", ...]} for tags such as RFC-003#7 in
    files that are not markdown."""
    tags, top = {}, TESTS_DIR or root
    numbers = {int(rfc_number(p)): rfc_number(p) for p in rfc_files(root)}
    for folder, dirs, files in os.walk(top):
        # A subfolder with its own PRD.md is another project, with its own RFC-001.
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")
                   and (not (Path(folder) / d / "PRD.md").exists() or Path(folder) / d == root)]
        for name in files:
            path = Path(folder) / name
            if name.lower().endswith((".md", ".mdx", ".lock")) or name in (LOCK_NAME, "trace-check.py") or path.is_symlink() or not path.is_file():
                continue
            try:
                if path.stat().st_size > 1_000_000:
                    continue
                data = path.read_bytes()
            except OSError:
                continue
            if b"RFC-" not in data or b"\0" in data:
                continue
            for no, line in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
                for num, crit in re.findall(r"\bRFC-(\d+)#(\d+(?:\.\d+)*[a-z]?)\b", line):
                    tags.setdefault((numbers.get(int(num), num), crit), []).append(f"{Path(os.path.relpath(path, root)).as_posix()}:{no}")
    return tags


LOCK_READER = []  # the READER of the script that wrote trace-lock.json, once it is loaded
OLD_WORDING = {}  # fingerprint -> wording, as trace-lock.json recorded it


def parse_lock(text):
    """(links, wording) of a lock file. The wording must match its hash, or a hand
    edit could show the reviewer of an accepted change something that was never there."""
    lock = json.loads(text)
    links, wording = lock["links"], lock["wording"]
    if lock["version"] != 1:
        raise ValueError
    for ups in links.values():
        for up, mark in ups.items():
            # Two branches that merge cleanly can still lose a wording; "was" is then unknown.
            if not isinstance(mark, str) or mark in wording and hashlib.sha256(wording[mark].encode("utf-8")).hexdigest()[:12] != mark:
                raise ValueError
    return links, wording


LOCK_ERRORS = (ValueError, KeyError, TypeError, AttributeError)


def merged_lock(text, current):
    """Both sides of a merge conflict in the lock, joined. Where they recorded different
    wordings, the one that is current was accepted by one side and stays; otherwise the
    first is kept, which fails and gets reread."""
    links, wording = {}, {}
    for side in (r"\1", r"\2"):
        one = re.sub(r"^<{7}.*\n((?:.*\n)*?)(?:\|{7}.*\n(?:.*\n)*?)?={7}\n((?:.*\n)*?)>{7}.*\n?", side, text, flags=re.M)
        # Where git joined the sides line by line, a comma can be missing or left over.
        one = re.sub(r",(\s*[}\]])", r"\1", re.sub(r'(["}])(\n\s*")', r"\1,\2", one))
        found, words = parse_lock(one)
        wording.update(words)
        for consumer, ups in found.items():
            for up, mark in ups.items():
                kept = links.setdefault(consumer, {})
                if up not in kept or mark == current.get(consumer, {}).get(up):
                    kept[up] = mark
    return links, wording


def load_lock(root, current=None):
    """The recorded links. `current` is given by --accept, which may settle a merge conflict."""
    path = root / LOCK_NAME
    if not path.exists():
        return None
    text = read(path)
    conflict = re.search(r"^<{7}", text, re.M)
    try:
        if conflict and current is None:
            fail(f"{LOCK_NAME} has a merge conflict -- run --accept without IDs: it joins what both sides recorded and accepts no change")
            return None
        links, wording = merged_lock(text, current) if conflict else parse_lock(text)
    except LOCK_ERRORS:
        fail(f"{LOCK_NAME} is not readable, was edited by hand, or was written by a newer trace-check.py -- update this script or restore the file from git;"
             " deleting it forgets what was reread")
        return None
    OLD_WORDING.update(wording)
    LOCK_READER[:] = [int(n) for n in re.findall(r'^ "reader": (\d+)', text, re.M)[:1]]
    return links


def git(root, *args):
    try:
        done = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    except OSError:
        return None
    return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else None


def check_since(root, links, criteria, finished, ref):
    """What happened to the lock since `ref`. Without this, removing the lock or
    recording it afresh turns every failure off, and nobody reviewing sees it.
    What a change was is read from `ref` and from the documents, never from the new
    lock, which the change under review could have written itself."""
    if git(root, "rev-parse", "--git-dir") is None:
        fail(f"--since {ref} needs git, and this folder in a git repository")
        return
    if git(root, "rev-parse", "--verify", "-q", f"{ref}^{{commit}}") is None:
        fail(f"--since {ref}: git does not know that commit here -- fetch it first")
        return
    # On a branch that is behind, what `ref` accepted meanwhile is not this branch's doing.
    base = (git(root, "merge-base", ref, "HEAD") or ref).strip()
    shown = git(root, "show", f"{base}:./{LOCK_NAME}")
    try:
        before, wording = parse_lock(shown) if shown else ({}, {})
    except LOCK_ERRORS:
        warn(f"{LOCK_NAME} at {ref} is not readable, so it cannot be compared")
        return
    here = os.path.relpath(root)
    restore = f"restore it (git{'' if here == '.' else f' -C {shlex.quote(here)}'} checkout {base[:12]} -- {LOCK_NAME}), then accept what you reread"
    if not (root / LOCK_NAME).exists():
        if not shown:
            return  # neither side has one
        fail(f"{LOCK_NAME} was removed -- {restore}")
        return
    now = load_lock(root)
    if now is None:
        return  # reported there
    # What rested on what at `ref`, recorded or not: a link recorded only now may hide an edit too.
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder)
        (copy / "RFCs").mkdir()
        names = (git(root, "ls-tree", "-r", "--name-only", "-z", base, "--", ".") or "").split("\0")
        for name in names:
            if re.fullmatch(r"(?:PRD|FEATURES|RULES|RFCS|TEST-STRATEGY)\.md|RFCs/RFC-[^/]*\.md", name):
                (copy / name).write_text(git(root, "show", f"{base}:./{name}") or "", encoding="utf-8")
        old_links, _, was_built = build_links(copy)
    recorded_then = {(c, up) for c, ups in before.items() for up in ups}
    for consumer, ups in old_links.items():
        for up, mark in ups.items():
            if (consumer, up) not in recorded_then and now.get(consumer, {}).get(up):
                before.setdefault(consumer, {})[up] = mark
                wording.setdefault(mark, WORDING.get(mark, ""))
    dropped, accepted = [], {}
    for consumer, ups in before.items():
        for up, mark in ups.items():
            current = links.get(consumer, {}).get(up)
            recorded = now.get(consumer, {}).get(up)
            if recorded is None and current:
                dropped.append(f"{consumer}:{up.split('#')[-1]}")
            elif recorded is None:
                accepted.setdefault((up, mark, None), []).append(consumer)
            elif recorded != mark:
                accepted.setdefault((up, mark, recorded), []).append(consumer)
    if dropped:
        few = ", ".join(dropped[:8]) + (f" and {len(dropped) - 8} more" if len(dropped) > 8 else "")
        fail(f"{LOCK_NAME} no longer records {few}, which it did at {ref} -- {restore}")
    same_edit = {}
    for (up, old, new), users in sorted(accepted.items(), key=lambda kv: natural(kv[0][0])):
        if new is None:
            NOTES.append(f"{up} is no longer cited by, or gone together with, {', '.join(users)}")
        elif old in wording and new in {**OLD_WORDING, **WORDING}:
            same_edit.setdefault(edit_of(wording[old], WORDING.get(new) or OLD_WORDING[new]), []).append((up, old, new, users))
        else:
            NOTES.append(f"{up}, accepted for {', '.join(users)}")
    for swap, group in same_edit.items():
        if len(group) > SAME_EDIT:
            NOTES.append(f"'{swap[0]}' became '{swap[1]}' in {len(group)} places: {', '.join(g[0] for g in group)}")
            continue
        for up, old, new, users in group:
            was, is_now = was_and_now(wording[old], WORDING.get(new) or OLD_WORDING[new], longest=None)
            NOTES.append(f"{up}, accepted for {', '.join(users)}\n          was: {was}\n          now: {is_now}")
    # Setting a built RFC back is what a change should do, and also the quietest way to pass.
    for num in sorted(c[5:] for c in was_built - finished):
        if num in criteria:
            old = before.get(f"CODE-{num}", {})
            moved = [n for n, c in criteria[num].items() if old.get(f"RFC-{num}#{n}") not in (None, fingerprint(c))]
            if moved:
                NOTES.append(f"RFC-{num} was built and is not any more: its code still does what criteria {', '.join(moved)} said before")


SAME_EDIT = 5  # more places than this with one identical edit are reported together


def edit_of(old, new):
    """(a, b) if replacing the word a by b everywhere turns old into new, else both whole."""
    first = next(((a, b) for a, b in zip(old.split(), new.split()) if a != b), None)
    if first:
        a, b = (w.strip(".,;:()") for w in first)
        if a and re.sub(rf"(?<!\w){re.escape(a)}(?!\w)", lambda _: b, old) == new:
            return a, b
    return old, new


def save_lock(root, links, current=None):
    ordered = {c: dict(sorted(links[c].items(), key=lambda kv: natural(kv[0]))) for c in sorted(links, key=natural)}
    known = {**OLD_WORDING, **WORDING}
    # The wording itself is kept, not only its hash, so a report can show what changed
    # without git: after a squash, in a shallow clone, or in an uncommitted edit.
    wording = {m: known[m] for m in sorted({m for ups in ordered.values() for m in ups.values()}) if m in known}
    # Until everything another version of this script recorded is settled, the lock stays marked as its work.
    reader = READER if not LOCK_READER or links == current or LOCK_READER[0] == READER else LOCK_READER[0]
    body = json.dumps({"version": 1, "reader": reader, "links": ordered, "wording": wording}, indent=1, ensure_ascii=False) + "\n"
    (root / LOCK_NAME).write_text(body, encoding="utf-8")


def home(node):
    """The file an ID is defined in."""
    prefix = re.match(r"[A-Z]+", node).group()
    if re.fullmatch(r"F\d+", node):
        return "FEATURES.md"
    return "PRD.md" if prefix in ("FR", "NFR", "REQ", "US", "G", "D") else "RULES.md"


def in_words(nodes):
    """"CLI-3 (rule), F8 (feature)" and "RFC-003 with its tests and code", so a report reads without a legend."""
    parts, numbers = [], {}
    for node in nodes:
        prefix, _, num = node.partition("-")
        if prefix in ("RFC", "TESTS", "CODE"):
            numbers.setdefault(num, []).append(prefix)
        else:
            parts.append(f"{node} ({'feature' if re.fullmatch(r'F[0-9]+', node) else 'rule'})")
    for num, kinds in sorted(numbers.items()):
        built = [w for k, w in (("TESTS", "test plan"), ("CODE", "code")) if k in kinds]
        parts.append(f"RFC-{num}" + (f" with its {' and '.join(built)}" if "RFC" in kinds and built else f"'s {' and '.join(built)}" if built else ""))
    return ", ".join(parts)


def check_links(root, links, criteria, finished, strict=False):
    tags = test_tags(root)
    for (num, crit), places in sorted(tags.items()):
        if criteria and num not in criteria:
            warn(f"{places[0]} names RFC-{num}#{crit}, but there is no RFC-{num}")
        if num in criteria and criteria[num] and crit not in criteria[num]:
            fail(f"{places[0]} names RFC-{num}#{crit}, but RFC-{num} has no criterion {crit}")
    for consumer in sorted((c for c in links if c in finished), key=natural):
        num = consumer[5:]
        tagged = {c for n, c in tags if n == num}
        missing = [c for c in criteria[num] if c not in tagged and c not in (ALL, REST) and "(removed)" not in criteria[num][c].lower()]
        if tagged and missing:
            warn(f"RFC-{num}: no test names criteria {', '.join(missing)} (tag: RFC-{num}#{missing[0]}) -- fine if they are checked by hand")
    had_lock = (root / LOCK_NAME).exists()
    lock = load_lock(root)
    if lock is None:
        if not had_lock and any(c.startswith("RFC-") for c in links):
            warn(f"no {LOCK_NAME}, so a requirement reworded after its RFC was written goes unnoticed -- run --accept to record the project as it stands")
        return
    if (LOCK_READER or [0])[0] != READER and any(links.get(c, {}).get(u, m) != m for c, ups in lock.items() for u, m in ups.items()):
        warn(f"{LOCK_NAME} was recorded by another version of this script, which read some documents differently: where 'was' and 'now' below differ in something nobody"
             " edited, accept it; where somebody did, reread as usual")
    # An RFC whose criteria cannot be found any more: say that once, not as ten lost citations.
    unreadable = set()
    for consumer, ups in lock.items():
        num = consumer.split("-")[-1]
        if consumer.startswith(("CODE-", "TESTS-")) and ups and f"RFC-{num}" in links and not criteria.get(num) and num not in unreadable:
            unreadable.add(num)
            fail(f"RFC-{num} had numbered acceptance criteria and has none now -- restore the '## Acceptance criteria' heading and the numbers")
    for consumer in sorted(set(lock) - set(links), key=natural):
        # CODE-n goes away whenever its RFC is set back to Spec changed.
        # TESTS-n goes when its criteria do, and those have their own checks.
        if not consumer.startswith(("CODE-", "TESTS-")):
            fail(f"{consumer} is recorded in {LOCK_NAME} but is gone, or cites nothing any more -- restore it, or mark it [REMOVED]"
                 f" where it was defined and confirm with --accept {consumer}")

    def difference(old_mark, new_mark, siblings=()):
        same = next((u for u, mark in siblings if mark == old_mark), None)
        if same:
            return f" the old text is now number {same.split('#')[1]} -- numbers must not move, because tests and reviews cite them"
        if old_mark not in OLD_WORDING or new_mark not in WORDING:
            return ""
        was, now = was_and_now(OLD_WORDING[old_mark], WORDING[new_mark])
        return f"\n          was: {was}\n          now: {now}"

    unrecorded = []
    moved_specs = {}  # RFC whose criteria changed -> RFCs that build on it
    reworded = {}  # (ID, old mark, new mark) -> what was written against the old wording
    for consumer in sorted(links, key=natural):
        known = lock.get(consumer, {})
        if consumer.split("-")[-1] in unreadable and consumer.startswith(("RFC-", "CODE-", "TESTS-")):
            continue
        siblings = links[consumer].items()
        changed = [u for u in links[consumer] if u in known and known[u] != links[consumer][u]]
        new = [u for u in links[consumer] if u not in known]
        lost = [u for u in known if u not in links[consumer] and not (u.startswith("RFC-") and u[4:] in unreadable)]
        if consumer.startswith("CODE-") and known:
            num = consumer[5:]
            moved = sorted(changed + new + lost, key=natural)
            if moved:
                numbers = [u.split("#")[1] for u in moved]
                tests = [p for n in numbers for p in tags.get((num, n), [])]
                detail = ""
                for u, n in zip(moved, numbers):
                    if u in changed:
                        detail += f"\n        {n}:" + difference(known[u], links[consumer][u], siblings)
                    else:
                        detail += f"\n        {n}: {'deleted' if u in lost else 'added'}"
                where = f"{'; tests: ' + ', '.join(tests) if tests else ''}{detail}"
                if consumer in finished:
                    fail(f"RFC-{num} is marked as built, but criteria {', '.join(numbers)} changed since its code was accepted"
                         f" -- set it to Spec changed and redo them, or, if the code already does what they say now, --accept {' '.join(f'{consumer}:{n}' for n in numbers)}{where}")
                else:
                    warn(f"RFC-{num} is unfinished, and criteria {', '.join(numbers)} changed since its code was recorded"
                         f" -- bring the code in line before setting it to Implemented, then --accept {' '.join(f'{consumer}:{n}' for n in numbers)}{where}")
            continue
        if consumer.startswith("TESTS-"):
            # Rows added or dropped are check_test_plan's business; here only the wording counts.
            num, code = consumer[6:], lock.get("CODE-" + consumer[6:], {})
            if changed:
                numbers = [u.split("#")[1] for u in changed]
                detail = "".join(f"\n        {n}:" + difference(known[u], links[consumer][u], siblings)
                                 for u, n in zip(changed, numbers) if "CODE-" + num not in links or code.get(u) != known[u])  # else shown under the code
                fail(f"RFC-{num} criteria {', '.join(numbers)} changed after their rows in TEST-STRATEGY.md were written"
                     f" -- fix the rows, then --accept {' '.join(f'{consumer}:{n}' for n in numbers)}{detail}")
            if new:
                unrecorded.append(consumer)
            continue
        for up in changed:
            if up.startswith("RFC-"):
                # Most RFCs use a small part of a predecessor, so this asks for a look
                # and does not fail: on a real project one reworded criterion would
                # otherwise fail every RFC after it.
                moved_specs.setdefault(up, []).append(consumer)
            else:
                reworded.setdefault((up, known[up], links[consumer][up]), []).append(consumer)
        if lost:
            # The quietest way to lose a requirement: nothing dangles once the citation goes too.
            fail(f"{consumer} no longer cites {', '.join(lost)}, which it was written against -- restore the citation, or confirm with --accept {' '.join(f'{consumer}:{u}' for u in lost)}")
        if new:
            unrecorded.append(consumer)
    # One entry per change, not per document: ten documents may rest on one reworded line.
    same_edit = {}
    for key in reworded:
        up, old_mark, new_mark = key
        same_edit.setdefault(edit_of(OLD_WORDING.get(old_mark, ""), WORDING[new_mark]), []).append(key)
    for (a, b), keys in same_edit.items():
        if len(keys) > SAME_EDIT:
            ups = sorted((k[0] for k in keys), key=natural)
            users = sorted({u for k in keys for u in reworded.pop(k)}, key=natural)
            fail(f"'{a}' became '{b}' in {len(ups)} places, and nothing else changed there: {', '.join(ups)}"
                 f"\n          written against them: {in_words(users)}"
                 f"\n          if that means the same everywhere, accept this one edit: --accept {shlex.quote(f'{a}=>{b}')}")
    for (up, old_mark, new_mark), users in sorted(reworded.items(), key=lambda kv: natural(kv[0][0])):
        further = sorted({d for u in users for d in downstream(links, u, past_rfcs=False)} - set(users), key=natural)
        fail(f"{up} in {home(up)} was reworded after {in_words(users)} {'was' if len(users) == 1 else 'were'} written against it{difference(old_mark, new_mark)}"
             + (f"\n          built on {'that' if len(users) == 1 else 'those'}: {in_words(further)}" if further else "")
             + f"\n          reread {'it' if len(users) == 1 else 'each'}, fix what no longer holds, then: --accept {' '.join(f'{u}:{up}' for u in users)}")
    for up, users in sorted(moved_specs.items(), key=lambda kv: natural(kv[0])):
        warn(f"{up}'s criteria changed after {', '.join(users)} {'was' if len(users) == 1 else 'were'} written on top of it -- check what each uses, then: --accept {' '.join(f'{u}:{up}' for u in users)}")
    if unrecorded:
        # What is merged unrecorded can be reworded by the next change without anyone being told.
        # Starting on an RFC is not that: its code is recorded when it is done.
        for say, names in ((fail if strict else warn, [u for u in unrecorded if not u.startswith("CODE-") or u in finished]),
                           (warn, [u for u in unrecorded if u.startswith("CODE-") and u not in finished])):
            if names:
                say(f"not recorded in {LOCK_NAME} yet: {', '.join(names)} -- run --accept once they match what they cite")


def accept(root, links, args):
    """Each argument is an ID, which accepts every change that ID rests on; ID:CHANGED,
    which accepts one of them and leaves the others failing; or "old=>new", which accepts
    every change that is nothing but that word replaced."""
    swaps = [tuple(a.split("=>")) for a in args if "=>" in a]
    args = [a for a in args if "=>" not in a]
    ids = [a for a in args if ":" not in a]
    pairs = [(c, f"RFC-{c.split('-')[1]}#{u}" if c.startswith(("CODE-", "TESTS-")) else u) for c, u in (a.split(":") for a in args if ":" in a)]
    lock = load_lock(root, links)
    if FAILS:
        print(f"trace-check: error: {FAILS[0]}", file=sys.stderr)
        return 2
    gone = [i for i in ids if i in (lock or {}) and i not in links and not i.startswith("CODE-")]
    unknown = [i for i in ids if i not in links and i not in gone]
    unknown += [f"{c}:{u}" for c, u in pairs if u not in links.get(c, {}) and u not in (lock or {}).get(c, {})]
    cites = {i: [c for c in sorted(links, key=natural) if i in links[c]] for i in unknown}
    for i in [i for i in unknown if cites[i]]:
        print(f"trace-check: {i} is what was written against. Accept it for what cites it: --accept {' '.join(f'{c}:{i}' for c in cites[i])}", file=sys.stderr)
        unknown.remove(i)
        if not unknown:
            return 2
    if unknown:
        print(f"trace-check: nothing to accept for {', '.join(unknown)}: it is not defined, does not"
              " cite that, or (CODE-n) its RFC is Not started", file=sys.stderr)
        return 2
    # Code whose RFC is back at Spec changed has no links now; keep its record, or
    # marking the RFC Implemented again would look like a first acceptance.
    kept = {c: dict(v) for c, v in (lock or {}).items() if c not in gone}
    if not links and lock is None:
        print("trace-check: nothing cites anything yet, so there is nothing to record")
        return 0
    recorded = 0
    for consumer, ups in links.items() if swaps else []:
        for up, mark in ups.items():
            old = kept.get(consumer, {}).get(up)
            if old != mark and old in OLD_WORDING and mark in WORDING and edit_of(OLD_WORDING[old], WORDING[mark]) in swaps:
                kept[consumer][up] = mark
                recorded += 1
    for consumer, up in pairs:
        if up in links.get(consumer, {}):
            kept.setdefault(consumer, {})[up] = links[consumer][up]
        else:
            kept.get(consumer, {}).pop(up, None)
            if not kept.get(consumer):
                kept.pop(consumer, None)
    for consumer in links:
        if consumer in ids:
            kept[consumer] = links[consumer]
        elif consumer.startswith("CODE-") and consumer in kept:
            continue  # a criterion added after the code was accepted is a change, not a first record
        elif not args and not swaps:
            for up, mark in links[consumer].items():
                if up not in kept.get(consumer, {}):
                    kept.setdefault(consumer, {})[up] = mark
                    recorded += 1
    for name in gone:
        if name.startswith("RFC-"):  # with the RFC itself go its code and its test plan
            for part in ("CODE", "TESTS"):
                kept.pop(f"{part}-{name[4:]}", None)
    if swaps and not recorded:
        print(f"trace-check: no change is only {', '.join(' => '.join(w) for w in swaps)}, so nothing was accepted", file=sys.stderr)
        return 2
    save_lock(root, kept, links)
    if swaps:
        print(f"trace-check: accepted {', '.join(' => '.join(w) for w in swaps)} in {recorded} link(s)")
        if not args:
            return 0
    if args:
        for i in ids:
            old, now = (lock or {}).get(i, {}), links.get(i, {})
            touched = sorted((u for u in {**old, **now} if old.get(u) != now.get(u)), key=natural)
            # Say what was waved through: an ID may rest on more changes than the one just reread.
            print(f"trace-check: accepted {i}: {', '.join(touched) if touched else 'nothing had changed'}")
        if pairs:
            print(f"trace-check: accepted {', '.join(a for a in args if ':' in a)}")
        return 0
    print(f"trace-check: recorded {recorded} new link(s) in {LOCK_NAME}." + (" Commit it with the documents." if recorded else ""))
    changed = [c for c in sorted(links, key=natural) if kept.get(c) != links[c] and
               (set(kept[c]) - set(links[c]) or any(kept[c].get(u) != h for u, h in links[c].items()))]
    if changed:
        # Accepting these in bulk would hide the very changes this file exists to show.
        print(f"  not accepted, because what they rely on changed: {', '.join(changed)}"
              " -- run the check without --accept: it shows what changed, and how to accept each once it is up to date")
    return 0


def impact(root, links, criteria, ids):
    known = set(links) | {u for v in links.values() for u in v}
    tags = test_tags(root)
    for node in ids:
        after = downstream(links, node)
        near = downstream(links, node, past_rfcs=False)
        if node not in known:
            print(f"{node}: nothing cites it, or it is not defined")
            continue
        print(f"{node}: {', '.join(near) if near else 'nothing downstream'}")
        if set(after) - set(near):
            print(f"  only through an RFC that builds on another: {', '.join(n for n in after if n not in near)}")
        built = [c[5:] for c in after if c.startswith("CODE-")]
        tests = sorted({p.rsplit(":", 1)[0] for (num, _), places in tags.items() if num in built for p in places})
        if tests:
            print(f"  tests: {', '.join(tests)}")
    return 0


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")  # a Windows pipe may be cp1252
    args = sys.argv[1:]
    if "--version" in args:
        print(f"trace-check {VERSION}")
        return 0
    if args and args[0] in ("-h", "--help"):
        print(__doc__.strip())
        return 0
    options = {}
    for name in ("--since", "--tests"):
        if name in args:
            at = args.index(name)
            if at + 1 == len(args) or args[at + 1].startswith("-"):
                print(f"trace-check: {name} needs a value", file=sys.stderr)
                return 2
            options[name] = args[at + 1]
            del args[at:at + 2]
    modes = [a for a in args if a in ("--accept", "--impact")]
    pair = rf"(?:{NODE}):(?:{NODE}|{CRITERION}|{ALL}|{REST})"
    ids = [a for a in args if re.fullmatch(NODE, a) or modes == ["--accept"] and (re.fullmatch(pair, a) or a.count("=>") == 1)] if modes else []
    paths = [a for a in args if a not in modes and a not in ids]
    if len(modes) > 1 or len(paths) > 1 or (paths and paths[0].startswith("-")) or (modes == ["--impact"] and not ids):
        odd = [a for a in paths if a.startswith("-") or modes and not Path(a).is_dir()]
        print((f"trace-check: not an option, a folder or an ID such as F8, RFC-003 or F8:FR-3: {' '.join(odd)}\n" if odd else "")
              + "trace-check: usage: trace-check.py [project-dir] [--accept [ID ...] | --impact ID ... | --since GIT-REF] [--tests DIR]"
              f"  (got: {' '.join(args)})", file=sys.stderr)
        return 2
    root = Path(paths[0] if paths else ".").resolve()
    # A mistyped path must not read as "nothing to check": a hook or CI job
    # gating on the exit code would pass without checking anything.
    if not root.is_dir():
        print(f"trace-check: error: '{root}' is not a directory", file=sys.stderr)
        return 2
    if "--tests" in options:
        global TESTS_DIR
        TESTS_DIR = Path(options["--tests"]).resolve()
        if not TESTS_DIR.is_dir():
            print(f"trace-check: error: '{TESTS_DIR}' is not a directory", file=sys.stderr)
            return 2
    if not (root / "PRD.md").exists():
        print(f"trace-check: no PRD.md in {root} -- nothing to check yet")
        return 2 if modes or "--since" in options else 0
    links, criteria, finished = build_links(root)
    if modes:
        return accept(root, links, ids) if modes == ["--accept"] else impact(root, links, criteria, ids)
    for name in ("PRD.md", "FEATURES.md", "RULES.md", "RFCS.md", "TEST-STRATEGY.md"):
        if (root / name).exists() and re.search("[\ufffd\0]", read(root / name)):
            fail(f"{name} is not UTF-8, so parts of it cannot be read -- save it as UTF-8")
    prd_ids = check_prd(root)
    features = check_features(root, prd_ids)
    rule_ids = check_rules(root)
    rfcs = check_rfcs(root, features, rule_ids)
    check_index(root, rfcs)
    check_test_plan(root, criteria)
    check_links(root, links, criteria, finished, "--since" in options)
    check_followed(root, links, prd_ids)
    if "--since" in options:
        check_since(root, links, criteria, finished, options["--since"])

    print(f"trace-check: {root}")
    print(f"  {len(prd_ids)} requirements, {len(features)} features, {len(rule_ids)} rules, {len(rfcs)} RFCs")
    for label, messages in (("FAIL", FAILS), ("WARN", WARNS)):
        for msg in dict.fromkeys(messages):
            print(f"  {label}  {printable(msg)}")
    if not features and not rule_ids:
        print("  INFO  no FEATURES.md or RULES.md, so only PRD.md, RFCs/ and RFCS.md are checked")
    elif STEPS:
        print(f"  INFO  not done yet: {'; '.join(STEPS)}")
    if NOTES:
        ref = options["--since"]
        ref = ref[:12] if re.fullmatch("[0-9a-f]{40}", ref) else ref
        print(f"  Accepted since {ref}. Whoever reviews this should agree that each was reread:")
        for msg in NOTES:
            print(f"  NOTE  {printable(msg)}")
    print(f"  {len(FAILS)} failure(s), {len(WARNS)} warning(s)")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
