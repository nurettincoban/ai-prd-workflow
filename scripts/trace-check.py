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
             code against criterion 7.
  --impact   List everything downstream of an ID, before you change it.
  --since    Compare trace-lock.json with the one in that commit or branch: fail if
             it or a link in it was removed, and list what was accepted since, so
             whoever reviews the change sees it. The GitHub Action passes the base branch.
  --tests    Where to look for tags such as RFC-003#7, when the tests are not in
             the project folder.
Exit:   0 = no failures (warnings allowed), 1 = at least one failure,
        2 = usage error (a path that is not a directory, an unknown option or ID).
Needs:  Python 3.8+, standard library only.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

FAILS = []
WARNS = []
NOTES = []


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
FENCED = "\u2502"  # put in front of lines inside ``` fences, so "# comment" is no heading and "1. x" no item


def mask_fences(text):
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


def definition(line, pattern):
    """(ID, indentation, heading level or 0, "item" or "bold") if the line defines an ID.

    Read as definitions: `- **FR-1**: x`, `1. FR-1 x`, `- [ ] **FR-1**: x`,
    `- [FR-1] x`, `### FR-1: x`, and a paragraph that opens `**FR-1**: x`."""
    m = re.match(rf"^(\s*)(?:(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?|(#{{1,6}})\s+)[*_\[]*({pattern})(?![A-Za-z0-9-])", line)
    if m:
        return m.group(3), len(m.group(1)), len(m.group(2) or ""), "item"
    m = re.match(rf"^( {{0,3}})(?:\*\*|__)({pattern})(?:(?:\*\*|__)\s*[:.\u2013\u2014-]|[:.]\s*(?:\*\*|__)|:[^*_]+(?:\*\*|__))", line)
    return (m.group(2), len(m.group(1)), 0, "bold") if m else None


def id_definitions(text, pattern):
    """(defined IDs, IDs defined more than once) for IDs matching `pattern`.

    An ID is defined by a list item (`- **SEC-3**: ...`, `1. **FR-1** ...`),
    a heading (`### FR-1: Title`) or the first column of a table. Documents
    mix these -- functional requirements in a table, non-functional ones as
    bullets -- so all three count. An ID repeated in a second table (an
    index, a coverage table) or in a table and a list is a reference, not a
    second definition; repeated within one table, or among list items and
    headings, it is.
    """
    bullets, bolds, tables = {}, set(), {}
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
        found = definition(line, pattern)
        if found and found[3] == "bold":
            bolds.add(found[0])  # a paragraph about FR-1 can open the same way, so repeats do not count
        elif found:
            bullets[found[0]] = bullets.get(found[0], 0) + 1
    duplicated = {i for i, n in bullets.items() if n > 1}
    duplicated |= {i for i, per in tables.items() if any(n > 1 for n in per.values())}
    return set(bullets) | set(tables) | bolds, duplicated


def check_prd(root):
    prd = root / "PRD.md"
    if not prd.exists():
        return set()
    text = read(prd)
    defined, duplicated = id_definitions(text, r"(?:FR|NFR)-\d+")
    for rid in sorted(duplicated):
        fail(f"PRD.md: requirement {rid} is defined more than once")
    if defined:
        for name in ["PRD.md", "RULES.md", "TEST-STRATEGY.md"] + sorted(f"RFCs/{p.name}" for p in (root / "RFCs").glob("RFC-*.md")):
            # FEATURES.md has its own check. Reviews and change requests are history and may name what is gone.
            cited = set(re.findall(r"\b(?:FR|NFR)-\d+\b", read(root / name))) if (root / name).exists() else set()
            for rid in sorted(cited - defined, key=natural):
                fail(f"{name}: cites {rid}, which PRD.md does not define")
    if not defined:
        warn("PRD.md: no requirement IDs (FR-n / NFR-n), so coverage from PRD to features cannot be checked")
    elif "## Product Type" not in text and "## Product type" not in text:
        warn("PRD.md: no 'Product Type' section; downstream commands will have to re-classify the product")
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
            if m and features.get(m.group(1), {}).get("priority") is None:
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
    mentioned = set(re.findall(r"\b(?:FR|NFR)-\d+\b", text))
    for rid in sorted(mentioned - prd_ids) if prd_ids else []:
        fail(f"FEATURES.md: cites {rid}, which PRD.md does not define")
    # Coverage counts feature rows only. A summary table listing every requirement
    # would otherwise make each one look covered, and a removed feature covers nothing.
    cited = set()
    for f in features.values():
        if f["status"] != "removed":
            cited |= set(re.findall(r"\b(?:FR|NFR)-\d+\b", f["row"]))
    if prd_ids:
        rules_text = read(root / "RULES.md") if (root / "RULES.md").exists() else ""
        # FEATURES.md can hand an NFR to the rules before RULES.md exists, on a line
        # such as "NFR-3, NFR-7: carried by RULES.md".
        handed_to_rules = set()
        for line in text.splitlines():
            if "RULES.md" in line and not line.lstrip().startswith("|"):
                handed_to_rules |= set(re.findall(r"\bNFR-\d+\b", line))
        for rid in sorted(prd_ids - cited, key=lambda r: (r.split("-")[0], int(r.split("-")[1]))):
            if rid.startswith("NFR") and (re.search(rf"\b{rid}\b", rules_text) or rid in handed_to_rules):
                continue  # non-functional requirements are often carried by rules instead
            fail(f"{rid} (PRD.md) is not covered by any feature -- add one, or list it as Won't Have")
    return features


# -------------------------------------------------------------- RULES.md
def check_rules(root):
    path = root / "RULES.md"
    if not path.exists():
        return set()
    ids, duplicated = id_definitions(read(path), r"[A-Z][A-Z0-9]*-\d+")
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
    for name in names:
        m = re.search(rf"^\s*(?:[-*]\s+)?[*_]*{name}[*_]*\s*:[*_]*\s*(.*)$", text, re.M | re.I)
        if m:
            return m.group(1)
    return None


def check_rfcs(root, features, rule_ids):
    folder = root / "RFCs"
    if not folder.is_dir():
        return {}
    rfcs = {}
    for path in sorted(folder.glob("RFC-*.md")):
        m = re.match(r"RFC-(\d+)", path.name)
        if not m:
            continue
        num = m.group(1)
        if num in rfcs:
            fail(f"RFCs/: two files claim RFC-{num}")
        text = read(path)
        feat_line = field(text, "Features")
        dep_line = field(text, "Depends on", "Builds upon", "Predecessors")
        rules_line = field(text, "Rules")
        if feat_line is None:
            fail(f"{path.name}: no '**Features**:' line, so its coverage cannot be traced")
        if dep_line is None:
            fail(f"{path.name}: no '**Depends on**:' line, so its predecessors are undeclared")
        rfcs[num] = {
            "file": path.name,
            "features": set(re.findall(r"\bF\d+\b", feat_line or "")),
            "deps": set(re.findall(r"RFC-(\d+)", dep_line or "")),
            "rules": set(re.findall(r"\b[A-Z][A-Z0-9]*-\d+\b", rules_line or "")) - {f"RFC-{n}" for n in re.findall(r"RFC-(\d+)", rules_line or "")},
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
def open_high_conflicts(text):
    """Entries under '## Open conflicts' written as '**C1** (High, open): ...'.
    Returns (id, set of RFC numbers the entry names) for each open High one."""
    m = re.search(r"^##\s+Open conflicts\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S | re.I)
    if not m:
        return []
    found = []
    for entry in re.split(r"\n(?=\s*(?:[-*]|\d+\.)\s)", m.group(1)):
        head = re.search(r"\*\*(C\d+)\*\*\s*\(([^)]*)\)", entry)
        if not head:
            continue
        words = set(re.findall(r"[a-z]+", head.group(2).lower()))
        if "high" in words and "open" in words:
            found.append((head.group(1), set(re.findall(r"RFC-(\d+)", entry))))
    return found


def check_index(root, rfcs):
    if not rfcs:
        return
    for name in ("FEATURES.md", "RULES.md"):
        if not (root / name).exists():
            fail(f"RFCs exist but {name} does not")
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
    for num in sorted((in_tables or listed) - set(rfcs)):
        fail(f"RFCS.md lists RFC-{num}, which has no file in RFCs/")
    if not (root / "TEST-STRATEGY.md").exists():
        warn("RFCs exist but TEST-STRATEGY.md does not -- run /test-strategy before implementing")
    # Status column: Implemented / Reviewed must be backed by a review record.
    for header, rows, _ in tables(text):
        cols = {h.lower(): i for i, h in enumerate(header)}
        if "status" not in cols:
            continue
        for row in rows:
            m = re.search(r"RFC-(\d+)", " ".join(row))
            if not m or cols["status"] >= len(row):
                continue
            status = status_of(row[cols["status"]])
            if not status.startswith(BUILT + UNFINISHED + ("not started", "deferred", "removed")):
                warn(f"RFCS.md gives RFC-{m.group(1)} the status '{row[cols['status']]}', which nothing here knows, so its code is not checked"
                     " -- use Not started, In progress, Implemented, Changes requested, Spec changed or Reviewed")
            review = root / "reviews" / f"REVIEW-RFC-{m.group(1)}.md"
            if ("review" in status or "changes requested" in status) and not review.exists():
                fail(f"RFCS.md marks RFC-{m.group(1)} as {row[cols['status']]}, but {review.relative_to(root).as_posix()} does not exist")
            elif "implemented" in status and not review.exists():
                warn(f"RFC-{m.group(1)} is implemented but not reviewed -- run /review-rfc {m.group(1)}")
            elif status.startswith("reviewed") and review.exists():
                # The last round decides: an RFC marked Reviewed whose latest
                # review still has blocking issues was never re-reviewed.
                verdicts = re.findall(r"overall verdict\W*(pass|needs work|fail)", read(review), re.I)
                if verdicts and verdicts[-1].lower() != "pass":
                    fail(f"RFCS.md marks RFC-{m.group(1)} as Reviewed, but the last verdict in {review.relative_to(root).as_posix()} is {verdicts[-1].upper()}")
                for c in open_high_conflicts(text):
                    if m.group(1) in c[1]:
                        fail(f"RFCS.md marks RFC-{m.group(1)} as Reviewed while High conflict {c[0]} that touches it is still open")
    if (root / "FEATURES.md").exists() and not (root / "PRD-REVIEW.md").exists():
        warn("PRD-REVIEW.md does not exist -- was the PRD verified with /verify-prd?")


# ------------------------------------- what was written against what (trace-lock.json)
LOCK_NAME = "trace-lock.json"
RESERVED = {"FR", "NFR", "RFC", "CODE", "TESTS"}  # prefixes a rule cannot use
NODE = r"[FGD]\d+|[A-Z][A-Z0-9]*-\d+"
CRITERION = r"\d+(?:\.\d+)*[a-z]?"
PRD_ID = r"(?:FR|NFR)-\d+|[GD]-?\d+"  # goals and decisions are optional, so only links use them
BUILT = ("implemented", "reviewed")
UNFINISHED = ("in progress", "changes requested", "spec changed")
SKIP_DIRS = {"node_modules", "vendor", "dist", "build", "target", "coverage", "venv", "__pycache__"}


WORDING = {}  # fingerprint -> wording, for everything build_links saw


def fingerprint(text, keep=True):
    """Hash of the wording. Emphasis, backticks, line wrapping, list markers, checkboxes
    and heading levels do not count: a formatter changes those in every line at once."""
    lines = [re.sub(r"^\s*(?:[-*+]\s+)?(?:\[[ xX]\]\s+)?(?:#{1,6}\s+)?", "", line) for line in text.replace(FENCED, "").splitlines()]
    plain = re.sub(r"[*`]", "", unicodedata.normalize("NFC", " ".join(lines)))
    plain = " ".join(re.sub(r"(?<!\w)(_+)([^_\s](?:[^_]*[^_\s])?)\1(?!\w)", r"\2", plain).split())
    mark = hashlib.sha256(plain.encode("utf-8")).hexdigest()[:12]
    if keep:
        WORDING[mark] = plain
    return mark


def was_and_now(old, new):
    """The part of two wordings that differs, with a few words around it."""
    a, b, glue, around = old.split(), new.split(), " ", 6
    if max(map(len, a + b), default=0) > 60:
        a, b, glue, around = old, new, "", 30  # Chinese and Japanese put no spaces between words
    start = 0
    while start < min(len(a), len(b)) and a[start] == b[start]:
        start += 1
    end = 0
    while end < min(len(a), len(b)) - start and a[-1 - end] == b[-1 - end]:
        end += 1

    def cut(parts):
        lo, hi = max(0, start - around), min(len(parts), len(parts) - end + around)
        middle = glue.join(parts[lo:hi])
        if len(middle) > 400:
            middle = middle[:400].rstrip() + " ..."
        return ("... " if lo else "") + middle + (" ..." if hi < len(parts) else "")
    return cut(a), cut(b)


def id_texts(text, pattern):
    """{ID: its full wording}. A list item runs to the next item at its own
    indentation or the next heading, a heading to the next heading of its level,
    a table definition to the end of its row. As in id_definitions, a list item
    or heading outranks a table row, which may be an index repeating the ID."""
    lines = mask_fences(text).splitlines()
    items, bolds, rows = {}, {}, {}
    for i, line in enumerate(lines):
        m = re.match(rf"^\s*\|\s*\**({pattern})\**\s*\|", line)
        if m:
            rows.setdefault(m.group(1), line)
            continue
        found = definition(line, pattern)
        if not found:
            continue
        node, indent, level, kind = found
        # "**FR-1: Title**" or "- **FR-1**: Title" with the requirement itself in the
        # paragraphs below. A full sentence stands alone: what follows is about the list.
        own = re.sub(r"[*_\[\]:]", " ", line.split(node, 1)[1]).strip()
        title_only = kind == "bold" or not own.endswith(".") and len(own.split()) <= 8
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
                if depth <= indent and (starts_item or after_gap or definition(nxt, pattern)):
                    break
            end += 1
        (items if kind == "item" else bolds).setdefault(node, "\n".join(lines[i:end]))
    # A table of titles with a "**FR-1**: ..." paragraph for each needs both.
    return {**bolds, **{n: f"{row}\n{bolds[n]}" if n in bolds else row for n, row in rows.items()}, **items}


def feature_texts(text):
    """{feature ID: its row without the Status column}, which changes as work proceeds."""
    found = {}
    for header, rows, _ in tables(text):
        names = [h.lower() for h in header]
        if "id" not in names:
            continue
        for row in rows:
            fid = re.sub(r"[*`]", "", row[names.index("id")]).strip() if len(row) > names.index("id") else ""
            if re.fullmatch(r"F\d+", fid):
                # An unescaped | inside a cell gives a row more cells than the header; keep them.
                names_of = names + [""] * (len(row) - len(names))
                found.setdefault(fid, " | ".join(c for n, c in zip(names_of, row) if n != "status"))
    return found


# The languages this repository's README is translated into.
CRITERIA_HEADINGS = (r"(?:acceptance|success) criteria\b|kabul (?:kriterleri|ölçütleri)|criterios de (?:aceptación|éxito)|"
                     r"受け?入れ?(?:基準|条件)|验收(?:标准|条件)|(?:인수|수용|수락) (?:기준|조건)")


def criteria_section(text):
    lines = mask_fences(text).splitlines()
    for i, line in enumerate(lines):
        m = re.match(rf"^(#{{2,4}})\s+(?:\d+(?:\.\d+)*[.)]?\s+)?[*_]*(?:{CRITERIA_HEADINGS})", line, re.I)
        if m:
            end = next((j for j in range(i + 1, len(lines)) if re.match(rf"^#{{1,{len(m.group(1))}}}\s", lines[j])), len(lines))
            return lines[i + 1:end]
    return None


def rfc_criteria(text, repeated=None):
    """{criterion number: wording} from the '## Acceptance criteria' section.

    Read as criteria: `1. x`, `**1.** x`, `- **AC-1**: x`, `- [ ] 1. x`, and a
    table whose first column holds the number. A number used twice is added to
    `repeated`; both wordings count."""
    criteria, current, base, gap = {}, None, None, False

    def add(number, wording):
        if number in criteria:
            if repeated is not None:
                repeated.append(number)
            wording = criteria[number] + "\n" + wording
        criteria[number] = wording

    for line in criteria_section(text) or []:
        if line.startswith(FENCED):
            if current:
                criteria[current] += "\n" + line
            continue
        if not line.strip():
            gap = True
            continue
        indent = len(line) - len(line.lstrip())
        row = re.match(rf"^\s*\|\s*[*_]*(?:AC|Criterion)?[-\s#]*({CRITERION})[*_.]*\s*\|(.*)", line, re.I)
        item = row or re.match(rf"^\s*(?:[-*+]\s+)?(?:\[[ xX]\]\s+)?(?:[*_]*(?:AC|Criterion)[-\s#]*({CRITERION})\b[*_.):\s]*|"
                               rf"[*_]*({CRITERION})(?:[*_]*[.):][*_]*|\*\*|__)\s+)(.*)", line, re.I)
        if item and (base is None or indent == base):
            current = next(g for g in item.groups()[:-1] if g)
            base = indent
            add(current, item.groups()[-1])
        elif line.startswith("#") or (indent <= (base or 0) and (gap or line.startswith("**"))):
            current = None  # a sub-heading or paragraph between criteria belongs to none of them
        elif current:
            criteria[current] += "\n" + line
        gap = False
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
                for a, b in re.findall(r"(\d+(?:\.\d+)*[a-z]?)(?:\s*(?:-|\u2013|to)\s*(\d+))?", lead.group(1)):
                    found.add(a)
                    if b and a.isdigit():
                        found |= {str(n) for n in range(int(a), min(int(b), int(a) + 200) + 1)}
    return planned


def check_criteria(root):
    for path in sorted((root / "RFCs").glob("RFC-*.md")):
        text, repeated = read(path), []
        found = rfc_criteria(text, repeated)
        for n in sorted(set(repeated), key=natural):
            fail(f"{path.name}: two criteria are numbered {n} -- tests and reviews cite them by number, so number them once through the whole RFC")
        # Silence here would look like a pass.
        if criteria_section(text) is None:
            if "\n## " in text:
                warn(f"{path.name}: no '## Acceptance criteria' section, so nothing here checks what it asks for")
        elif not found:
            warn(f"{path.name}: no numbered acceptance criteria found, so changes to them cannot be seen (expected: '1. ...')")


def check_test_plan(root, criteria):
    path = root / "TEST-STRATEGY.md"
    for num, planned in sorted(planned_criteria(read(path)).items()) if path.exists() else []:
        live = [n for n, c in criteria.get(num, {}).items() if "(removed)" not in c.lower()]
        missing = [n for n in live if n not in planned]
        if live and missing:
            fail(f"TEST-STRATEGY.md has no row for RFC-{num} criteria {', '.join(missing)} -- rerun /test-strategy for it")
        if criteria.get(num):
            for n in sorted(planned - set(criteria[num]), key=natural):
                fail(f"TEST-STRATEGY.md plans a test for RFC-{num} criterion {n}, which does not exist")


def status_of(cell):
    """The Status without emphasis or an emoji in front: "✅ **Reviewed**" is reviewed."""
    return re.sub(r"^[^a-z]+", "", re.sub(r"[*`_]", "", cell).lower()).strip()


def rfc_statuses(root):
    statuses = {}
    index = root / "RFCS.md"
    for header, rows, _ in tables(read(index)) if index.exists() else []:
        names = [h.lower() for h in header]
        if "status" not in names:
            continue
        for row in rows:
            m = re.search(r"RFC-(\d+)", row[0]) if len(row) > names.index("status") else None
            if m:
                statuses[m.group(1)] = status_of(row[names.index("status")])
    return statuses


def natural(node):
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", node)]


def build_links(root):
    """{consumer: {what it relies on: fingerprint}} for the project as it is now."""
    def text_of(name):
        return read(root / name) if (root / name).exists() else ""

    prd = id_texts(text_of("PRD.md"), PRD_ID)
    rules = {i: t for i, t in id_texts(text_of("RULES.md"), r"[A-Z][A-Z0-9]*-\d+").items() if i.split("-")[0] not in RESERVED}
    features = feature_texts(text_of("FEATURES.md"))
    links, specs = {}, {}

    def link(consumer, ids, source):
        found = {i: fingerprint(source[i], keep=source is not specs) for i in ids if i in source}
        if found:
            links.setdefault(consumer, {}).update(found)

    for fid, row in features.items():
        link(fid, re.findall(rf"\b(?:{PRD_ID})\b", row), prd)
    for rid, wording in rules.items():
        link(rid, re.findall(rf"\b(?:{PRD_ID})\b", wording), prd)
    folder = root / "RFCs"
    rfcs = {}
    for path in sorted(folder.glob("RFC-*.md")) if folder.is_dir() else []:
        m = re.match(r"RFC-(\d+)", path.name)
        if m:
            rfcs.setdefault(m.group(1), read(path))
    criteria = {num: rfc_criteria(text) for num, text in rfcs.items()}
    specs.update({f"RFC-{num}": "\n".join(f"{n}. {c}" for n, c in crit.items()) for num, crit in criteria.items() if crit})
    statuses = rfc_statuses(root)
    for num, text in rfcs.items():
        name = f"RFC-{num}"
        # The header lines are often shorter than what the criteria rely on, so an ID
        # cited in a criterion counts too. Prose elsewhere may only mention an ID.
        body = "\n".join(criteria[num].values())
        link(name, re.findall(r"\bF\d+\b", f"{field(text, 'Features')} {body}"), features)
        link(name, re.findall(r"\b[A-Z][A-Z0-9]*-\d+\b", f"{field(text, 'Rules')} {body}"), rules)
        link(name, re.findall(rf"\b(?:{PRD_ID})\b", body), prd)
        link(name, re.findall(r"RFC-\d+", field(text, "Depends on", "Builds upon", "Predecessors") or ""), specs)
        # In progress and Changes requested count too: that code exists, and a criterion
        # reworded under it is as easy to miss. check_links only fails on finished RFCs.
        if statuses.get(num, "not started").startswith(BUILT + UNFINISHED):
            link(f"CODE-{num}", [f"{name}#{n}" for n in criteria[num]],
                 {f"{name}#{n}": c for n, c in criteria[num].items()})
    for num, planned in planned_criteria(text_of("TEST-STRATEGY.md")).items():
        link(f"TESTS-{num}", [f"RFC-{num}#{n}" for n in sorted(planned, key=natural)],
             {f"RFC-{num}#{n}": c for n, c in criteria.get(num, {}).items()})
    finished = {f"CODE-{num}" for num, status in statuses.items() if status.startswith(BUILT)}
    return links, criteria, finished


def downstream(links, start, past_rfcs=True):
    """Every consumer of `start`, direct or through another, in link order. Almost every
    RFC builds on an earlier one, so past_rfcs=False stops there to keep the list short."""
    seen, queue = [], [start]
    while queue:
        node = queue.pop(0)
        for consumer in sorted(links, key=natural):
            hit = any(up == node or up.startswith(node + "#") for up in links[consumer])
            if node.startswith("RFC-") and consumer.startswith("RFC-") and not past_rfcs:
                continue
            if hit and consumer not in seen and consumer != start:
                seen.append(consumer)
                queue.append(consumer)
    return seen


TESTS_DIR = None  # --tests


def test_tags(root):
    """{(RFC number, criterion): ["path:line", ...]} for tags such as RFC-003#7 in
    files that are not markdown."""
    tags, top = {}, TESTS_DIR or root
    for folder, dirs, files in os.walk(top):
        # A subfolder with its own PRD.md is another project, with its own RFC-001.
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")
                   and (not (Path(folder) / d / "PRD.md").exists() or Path(folder) / d == root)]
        for name in files:
            path = Path(folder) / name
            if name.lower().endswith((".md", ".mdx", ".lock")) or name in (LOCK_NAME, "trace-check.py") or path.is_symlink():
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
                    tags.setdefault((num, crit), []).append(f"{Path(os.path.relpath(path, root)).as_posix()}:{no}")
    return tags


OLD_WORDING = {}  # fingerprint -> wording, as trace-lock.json recorded it


def parse_lock(text):
    lock = json.loads(text)
    links, wording = lock["links"], lock["wording"]
    if lock["version"] != 1 or not isinstance(wording, dict) or not all(isinstance(v, dict) for v in links.values()):
        raise ValueError
    OLD_WORDING.update(wording)
    return links


def load_lock(root):
    path = root / LOCK_NAME
    if not path.exists():
        return None
    text = read(path)
    try:
        return parse_lock(text)
    except (ValueError, KeyError, TypeError, AttributeError):
        # A merge conflict in the lock must not read as "nothing recorded".
        if re.search(r"^<{7} ", text, re.M):
            fail(f"{LOCK_NAME} has a merge conflict -- take either side whole (git checkout --ours {LOCK_NAME}), run this again,"
                 " reread what it names, then --accept; nothing is lost, only asked again")
        else:
            fail(f"{LOCK_NAME} is not readable, or a newer trace-check.py wrote it -- update this script or restore the file from git;"
                 " deleting it forgets what was reread")
        return None


def check_since(root, links, ref):
    """What happened to the lock since `ref`. Without this, removing the lock or
    recording it afresh turns every failure off, and nobody reviewing sees it."""
    shown = subprocess.run(["git", "-C", str(root), "show", f"{ref}:./{LOCK_NAME}"], capture_output=True)
    if shown.returncode:
        known = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "-q", f"{ref}^{{commit}}"], capture_output=True)
        if known.returncode:
            fail(f"--since {ref}: git does not know that commit here -- fetch it first")
        return  # no lock there yet
    try:
        before = parse_lock(shown.stdout.decode("utf-8", "replace"))
    except (ValueError, KeyError, TypeError, AttributeError):
        warn(f"{LOCK_NAME} at {ref} is not readable, so it cannot be compared")
        return
    if not (root / LOCK_NAME).exists():
        fail(f"{LOCK_NAME} was removed -- restore it (git checkout {ref} -- {LOCK_NAME}), then accept what you reread")
        return
    now = load_lock(root)
    if now is None:
        return  # reported there
    dropped, accepted = [], {}
    for consumer, ups in before.items():
        for up, mark in ups.items():
            still_cited = up in links.get(consumer, {})
            if up not in now.get(consumer, {}):
                if still_cited:
                    dropped.append(f"{consumer}:{up.split('#')[-1]}")
                else:
                    accepted.setdefault((up, mark, None), []).append(consumer)
            elif now[consumer][up] != mark:
                accepted.setdefault((up, mark, now[consumer][up]), []).append(consumer)
    if dropped:
        few = ", ".join(dropped[:8]) + (f" and {len(dropped) - 8} more" if len(dropped) > 8 else "")
        fail(f"{LOCK_NAME} no longer records {few}, which it did at {ref} -- restore it (git checkout {ref} -- {LOCK_NAME}), then accept what you reread")
    for (up, old, new), users in sorted(accepted.items(), key=lambda kv: natural(kv[0][0])):
        if new is None:
            NOTES.append(f"{up} is no longer cited by, or gone together with, {', '.join(users)}")
        elif old in OLD_WORDING and new in OLD_WORDING:
            was, is_now = was_and_now(OLD_WORDING[old], OLD_WORDING[new])
            NOTES.append(f"{up}, accepted for {', '.join(users)}\n          was: {was}\n          now: {is_now}")


def save_lock(root, links):
    ordered = {c: dict(sorted(links[c].items(), key=lambda kv: natural(kv[0]))) for c in sorted(links, key=natural)}
    known = {**OLD_WORDING, **WORDING}
    # The wording itself is kept, not only its hash, so a report can show what changed
    # without git: after a squash, in a shallow clone, or in an uncommitted edit.
    wording = {m: known[m] for m in sorted({m for ups in ordered.values() for m in ups.values()}) if m in known}
    body = json.dumps({"version": 1, "links": ordered, "wording": wording}, indent=1, ensure_ascii=False) + "\n"
    (root / LOCK_NAME).write_text(body, encoding="utf-8")


def home(node):
    """The file an ID is defined in."""
    prefix = re.match(r"[A-Z]+", node).group()
    if re.fullmatch(r"F\d+", node):
        return "FEATURES.md"
    return "PRD.md" if prefix in ("FR", "NFR", "G", "D") else "RULES.md"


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


def check_links(root, links, criteria, finished):
    tags = test_tags(root)
    for (num, crit), places in sorted(tags.items()):
        if num in criteria and criteria[num] and crit not in criteria[num]:
            fail(f"{places[0]} names RFC-{num}#{crit}, but RFC-{num} has no criterion {crit}")
    for consumer in sorted((c for c in links if c in finished), key=natural):
        num = consumer[5:]
        tagged = {c for n, c in tags if n == num}
        missing = [c for c in criteria[num] if c not in tagged and "(removed)" not in criteria[num][c].lower()]
        if tagged and missing:
            warn(f"RFC-{num}: no test names criteria {', '.join(missing)} (tag: RFC-{num}#{missing[0]}) -- fine if they are checked by hand")
    had_lock = (root / LOCK_NAME).exists()
    lock = load_lock(root)
    if lock is None:
        if not had_lock and any(c.startswith("RFC-") for c in links):
            warn(f"no {LOCK_NAME}, so a requirement reworded after its RFC was written goes unnoticed -- run --accept to record the project as it stands")
        return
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
                         f" -- set it to Spec changed and redo them, or --accept {consumer} if the code already does what they say now{where}")
                else:
                    warn(f"RFC-{num} is unfinished, and criteria {', '.join(numbers)} changed since its code was recorded"
                         f" -- bring the code in line before setting it to Implemented, then --accept {consumer}{where}")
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
    for (up, old_mark, new_mark), users in sorted(reworded.items(), key=lambda kv: natural(kv[0][0])):
        further = sorted({d for u in users for d in downstream(links, u, past_rfcs=False)} - set(users), key=natural)
        fail(f"{up} in {home(up)} was reworded after {in_words(users)} {'was' if len(users) == 1 else 'were'} written against it{difference(old_mark, new_mark)}"
             + (f"\n          built on {'that' if len(users) == 1 else 'those'}: {in_words(further)}" if further else "")
             + f"\n          reread {'it' if len(users) == 1 else 'each'}, fix what no longer holds, then: --accept {' '.join(f'{u}:{up}' for u in users)}")
    for up, users in sorted(moved_specs.items(), key=lambda kv: natural(kv[0])):
        warn(f"{up}'s criteria changed after {', '.join(users)} {'was' if len(users) == 1 else 'were'} written on top of it -- check what each uses, then --accept it")
    if unrecorded:
        warn(f"not recorded in {LOCK_NAME} yet: {', '.join(unrecorded)} -- run --accept once they match what they cite")


def accept(root, links, args):
    """Each argument is an ID, which accepts every change that ID rests on, or
    ID:CHANGED, which accepts one of them and leaves the others failing."""
    ids = [a for a in args if ":" not in a]
    pairs = [(c, f"RFC-{c.split('-')[1]}#{u}" if c.startswith(("CODE-", "TESTS-")) else u) for c, u in (a.split(":") for a in args if ":" in a)]
    lock = load_lock(root)
    if FAILS:
        print(f"trace-check: error: {FAILS[0]}", file=sys.stderr)
        return 2
    gone = [i for i in ids if i in (lock or {}) and i not in links and not i.startswith("CODE-")]
    unknown = [i for i in ids if i not in links and i not in gone]
    unknown += [f"{c}:{u}" for c, u in pairs if u not in links.get(c, {}) and u not in (lock or {}).get(c, {})]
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
        elif not args:
            for up, mark in links[consumer].items():
                if up not in kept.get(consumer, {}):
                    kept.setdefault(consumer, {})[up] = mark
                    recorded += 1
    save_lock(root, kept)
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
        print(f"  not accepted, because what they rely on changed: {', '.join(changed)} -- reread each, then --accept it by name")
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
    args = sys.argv[1:]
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
    pair = rf"(?:{NODE}):(?:{NODE}|{CRITERION})"
    ids = [a for a in args if re.fullmatch(NODE, a) or modes == ["--accept"] and re.fullmatch(pair, a)] if modes else []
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
    prd_ids = check_prd(root)
    features = check_features(root, prd_ids)
    rule_ids = check_rules(root)
    rfcs = check_rfcs(root, features, rule_ids)
    check_index(root, rfcs)
    check_criteria(root)
    check_test_plan(root, criteria)
    check_links(root, links, criteria, finished)
    if "--since" in options:
        check_since(root, links, options["--since"])

    print(f"trace-check: {root}")
    print(f"  {len(prd_ids)} requirements, {len(features)} features, {len(rule_ids)} rules, {len(rfcs)} RFCs")
    for label, messages in (("FAIL", FAILS), ("WARN", WARNS)):
        for msg in dict.fromkeys(messages):
            print(f"  {label}  {printable(msg)}")
    if NOTES:
        print(f"  Accepted since {options['--since']}. Whoever reviews this should agree that each was reread:")
        for msg in NOTES:
            print(f"  NOTE  {printable(msg)}")
    print(f"  {len(FAILS)} failure(s), {len(WARNS)} warning(s)")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
