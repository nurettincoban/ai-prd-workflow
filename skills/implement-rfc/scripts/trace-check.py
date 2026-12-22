#!/usr/bin/env python3
"""Deterministic traceability check for an ai-prd-workflow project.

Checks what a script can check reliably -- that IDs exist, that every
requirement and Must-have feature is covered, that RFC dependencies point
backwards, that the index and the review records agree with the files on
disk, and that no RFC is marked Reviewed while its last review round says
NEEDS WORK or a High conflict touching it is still open. Whether a reference points at the RIGHT thing is still a judgement
call for the reviewer; this only guarantees it points at SOMETHING.

It also remembers what each document was written against. trace-lock.json
holds a fingerprint of every requirement, rule, feature and criterion that
something else relies on. When one is reworded later, whatever was written or
built on the old wording fails the check until someone rereads it and accepts
the new wording by name. Commit trace-lock.json with the documents.

Usage:  python3 trace-check.py [project-dir]
        python3 trace-check.py [project-dir] --accept [ID ...]
        python3 trace-check.py [project-dir] --impact ID [ID ...]
  --accept   Without IDs: record whatever is not recorded yet; what changed is
             never accepted this way. With IDs: accept the new wording for what
             you reread: F8, SEC-3, RFC-003 (the document), or CODE-003 (the
             code built from RFC-003).
  --impact   List everything downstream of an ID, before you change it.
Exit:   0 = no failures (warnings allowed), 1 = at least one failure,
        2 = usage error (a path that is not a directory, an unknown option or ID).
Needs:  Python 3.8+, standard library only.
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

FAILS = []
WARNS = []


def fail(msg):
    FAILS.append(msg)


def warn(msg):
    WARNS.append(msg)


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
    bullets, tables = {}, {}
    table_no, in_table = -1, False
    for line in text.splitlines():
        if line.strip().startswith("|"):
            if not in_table:
                table_no, in_table = table_no + 1, True
            m = re.match(rf"^\s*\|\s*\**({pattern})\**\s*\|", line)
            if m:
                per_table = tables.setdefault(m.group(1), {})
                per_table[table_no] = per_table.get(table_no, 0) + 1
            continue
        in_table = False
        m = re.match(rf"^\s*(?:[-*]|\d+[.)]|#{{1,6}})\s+\**({pattern})\**\b", line)
        if m:
            bullets[m.group(1)] = bullets.get(m.group(1), 0) + 1
    duplicated = {i for i, n in bullets.items() if n > 1}
    duplicated |= {i for i, per in tables.items() if any(n > 1 for n in per.values())}
    return set(bullets) | set(tables), duplicated


def check_prd(root):
    prd = root / "PRD.md"
    if not prd.exists():
        return set()
    text = read(prd)
    defined, duplicated = id_definitions(text, r"(?:FR|NFR)-\d+")
    for rid in sorted(duplicated):
        fail(f"PRD.md: requirement {rid} is defined more than once")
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
    if not ids:
        warn("RULES.md: rules have no IDs, so RFCs, reviews and change requests cannot cite them")
    return ids


# ------------------------------------------------------------------ RFCs
def field(text, *names):
    for name in names:
        m = re.search(rf"^\s*(?:[-*]\s+)?\**{name}\**\s*:\**\s*(.*)$", text, re.M | re.I)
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
            status = row[cols["status"]].lower()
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
NODE = r"(?:FR|NFR|RFC|CODE)-\d+|F\d+|[A-Z][A-Z0-9]*-\d+"
BUILT = ("implemented", "reviewed")
SKIP_DIRS = {"node_modules", "vendor", "dist", "build", "target", "coverage", "venv", "__pycache__"}


def fingerprint(text):
    """Hash of the wording. Emphasis, backticks and line wrapping do not count."""
    return hashlib.sha256(" ".join(re.sub(r"[*`]", "", text).split()).encode("utf-8")).hexdigest()[:12]


def id_texts(text, pattern):
    """{ID: its full wording}. A list item runs to the next item at its own
    indentation or the next heading, a heading to the next heading of its level,
    a table definition to the end of its row. As in id_definitions, a list item
    or heading outranks a table row, which may be an index repeating the ID."""
    lines = text.splitlines()
    items, rows = {}, {}
    for i, line in enumerate(lines):
        m = re.match(rf"^\s*\|\s*\**({pattern})\**\s*\|", line)
        if m:
            rows.setdefault(m.group(1), line)
            continue
        m = re.match(rf"^(\s*)(?:[-*]|\d+[.)]|(#{{1,6}}))\s+\**({pattern})\**\b", line)
        if not m or m.group(3) in items:
            continue
        indent, level = len(m.group(1)), len(m.group(2) or "")
        end = i + 1
        while end < len(lines):
            nxt = lines[end]
            heading = re.match(r"^(#{1,6})\s", nxt)
            if heading and (not level or len(heading.group(1)) <= level):
                break
            if not level and nxt.strip():
                depth = len(nxt) - len(nxt.lstrip())
                starts_item = re.match(r"^\s*(?:[-*]|\d+[.)])\s", nxt)
                if (starts_item and depth <= indent) or (not lines[end - 1].strip() and depth <= indent):
                    break
            end += 1
        items[m.group(3)] = "\n".join(lines[i:end])
    return {**rows, **items}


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


def rfc_criteria(text):
    """{criterion number: wording} from the '## Acceptance criteria' section."""
    m = re.search(r"^(#{2,4})\s+(?:\d+[.)]?\s+)?Acceptance criteria\b.*?$(.*?)(?=^#{1,2}\s|\Z)", text, re.M | re.S | re.I)
    criteria, current = {}, None
    for line in (m.group(2) if m else "").splitlines():
        item = re.match(r"^(\d+[a-z]?)[.)]\s+(.*)", line)
        if item:
            current = item.group(1)
            criteria[current] = item.group(2)
        elif not line.strip() or line.startswith(("#", "**")):
            current = None  # a sub-heading between criteria belongs to none of them
        elif current:
            criteria[current] += "\n" + line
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
                lead = re.match(r"\s*(?:(?:ACs?|criteri(?:on|a))\s*)?((?:#?\d+[a-z]?\s*(?:,|-|\u2013|to|and|&|/)?\s*(?:AC\s*)?)+)", cell, re.I)
                if not lead:
                    continue
                for a, b in re.findall(r"(\d+[a-z]?)(?:\s*(?:-|\u2013|to)\s*(\d+))?", lead.group(1)):
                    found.add(a)
                    if b and a.isdigit():
                        found |= {str(n) for n in range(int(a), min(int(b), int(a) + 200) + 1)}
    return planned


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
                statuses[m.group(1)] = re.sub(r"[*`]", "", row[names.index("status")]).strip().lower()
    return statuses


def natural(node):
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", node)]


def build_links(root):
    """{consumer: {what it relies on: fingerprint}} for the project as it is now."""
    def text_of(name):
        return read(root / name) if (root / name).exists() else ""

    prd = id_texts(text_of("PRD.md"), r"(?:FR|NFR)-\d+")
    rules = id_texts(text_of("RULES.md"), r"[A-Z][A-Z0-9]*-\d+")
    features = feature_texts(text_of("FEATURES.md"))
    links = {}

    def link(consumer, ids, source):
        found = {i: fingerprint(source[i]) for i in ids if i in source}
        if found:
            links.setdefault(consumer, {}).update(found)

    for fid, row in features.items():
        link(fid, re.findall(r"\b(?:FR|NFR)-\d+\b", row), prd)
    for rid, wording in rules.items():
        link(rid, re.findall(r"\b(?:FR|NFR)-\d+\b", wording), prd)
    folder = root / "RFCs"
    rfcs = {}
    for path in sorted(folder.glob("RFC-*.md")) if folder.is_dir() else []:
        m = re.match(r"RFC-(\d+)", path.name)
        if m:
            rfcs.setdefault(m.group(1), read(path))
    criteria = {num: rfc_criteria(text) for num, text in rfcs.items()}
    specs = {f"RFC-{num}": "\n".join(f"{n}. {c}" for n, c in crit.items()) for num, crit in criteria.items() if crit}
    statuses = rfc_statuses(root)
    for num, text in rfcs.items():
        name = f"RFC-{num}"
        # The header lines are often shorter than what the criteria rely on, so an ID
        # cited in a criterion counts too. Prose elsewhere may only mention an ID.
        body = "\n".join(criteria[num].values())
        link(name, re.findall(r"\bF\d+\b", f"{field(text, 'Features')} {body}"), features)
        link(name, re.findall(r"\b[A-Z][A-Z0-9]*-\d+\b", f"{field(text, 'Rules')} {body}"), rules)
        link(name, re.findall(r"\b(?:FR|NFR)-\d+\b", body), prd)
        link(name, re.findall(r"RFC-\d+", field(text, "Depends on", "Builds upon", "Predecessors") or ""), specs)
        # Code is only claimed to match its RFC while the index says so. An RFC set
        # back to Spec changed or Changes requested already admits that it does not.
        if statuses.get(num, "").startswith(BUILT):
            link(f"CODE-{num}", [f"{name}#{n}" for n in criteria[num]],
                 {f"{name}#{n}": c for n, c in criteria[num].items()})
    return links, criteria


def downstream(links, start):
    """Every consumer of `start`, direct or through another, in link order."""
    seen, queue = [], [start]
    while queue:
        node = queue.pop(0)
        for consumer in sorted(links, key=natural):
            hit = any(up == node or up.startswith(node + "#") for up in links[consumer])
            if hit and consumer not in seen and consumer != start:
                seen.append(consumer)
                queue.append(consumer)
    return seen


def test_tags(root):
    """{(RFC number, criterion): ["path:line", ...]} for tags such as RFC-003#7 in
    files that are not markdown."""
    tags = {}
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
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
                for num, crit in re.findall(r"\bRFC-(\d+)#(\d+[a-z]?)\b", line):
                    tags.setdefault((num, crit), []).append(f"{path.relative_to(root).as_posix()}:{no}")
    return tags


def load_lock(root):
    path = root / LOCK_NAME
    if not path.exists():
        return None
    try:
        links = json.loads(read(path))["links"]
        if not all(isinstance(v, dict) for v in links.values()):
            raise ValueError
        return links
    except (ValueError, KeyError, TypeError, AttributeError):
        # A merge conflict in the lock must not read as "nothing recorded".
        fail(f"{LOCK_NAME} is not readable -- restore it from git; deleting it forgets what was reread")
        return None


def save_lock(root, links):
    ordered = {c: dict(sorted(links[c].items(), key=lambda kv: natural(kv[0]))) for c in sorted(links, key=natural)}
    body = json.dumps({"version": 1, "links": ordered}, indent=1) + "\n"
    (root / LOCK_NAME).write_text(body, encoding="utf-8")


def check_links(root, links, criteria):
    tags = test_tags(root)
    for (num, crit), places in sorted(tags.items()):
        if num in criteria and criteria[num] and crit not in criteria[num]:
            fail(f"{places[0]} names RFC-{num}#{crit}, but RFC-{num} has no criterion {crit}")
    for consumer in sorted((c for c in links if c.startswith("CODE-")), key=natural):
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
    unrecorded = []
    moved_specs = {}  # RFC whose criteria changed -> RFCs that build on it
    for consumer in sorted(links, key=natural):
        known = lock.get(consumer, {})
        changed = [u for u in links[consumer] if u in known and known[u] != links[consumer][u]]
        new = [u for u in links[consumer] if u not in known]
        if consumer.startswith("CODE-") and known:
            num = consumer[5:]
            moved = [u.split("#")[1] for u in changed + new]
            if moved:
                tests = [p for c in moved for p in tags.get((num, c), [])]
                fail(f"RFC-{num} is marked as built, but criteria {', '.join(moved)} changed since its code was accepted"
                     f" -- set it to Spec changed and redo them{'; tests: ' + ', '.join(tests) if tests else ''}")
            continue
        for up in [u for u in changed if u.startswith("RFC-")]:
            # Most RFCs use a small part of a predecessor, so this asks for a look
            # and does not fail: on a real project one reworded criterion would
            # otherwise fail every RFC after it.
            moved_specs.setdefault(up, []).append(consumer)
        changed = [u for u in changed if not u.startswith("RFC-")]
        if changed:
            after = downstream(links, consumer)
            fail(f"{consumer} was written against an older {', '.join(changed)} -- reread it, fix it if needed, then --accept {consumer}"
                 + (f" (relies on it: {', '.join(after)})" if after else ""))
        if new:
            unrecorded.append(consumer)
    for up, users in sorted(moved_specs.items(), key=lambda kv: natural(kv[0])):
        warn(f"{up}'s criteria changed after {', '.join(users)} were written on top of it -- check what each uses, then --accept it")
    if unrecorded:
        warn(f"not recorded in {LOCK_NAME} yet: {', '.join(unrecorded)} -- run --accept once they match what they cite")


def accept(root, links, ids):
    lock = load_lock(root)
    if FAILS:
        print(f"trace-check: error: {FAILS[0]}", file=sys.stderr)
        return 2
    unknown = [i for i in ids if i not in links]
    if unknown:
        print(f"trace-check: nothing to accept for {', '.join(unknown)}: it is not defined, cites nothing, or"
              " (CODE-n) its RFC is not Implemented or Reviewed", file=sys.stderr)
        return 2
    # Code whose RFC is back at Spec changed has no links now; keep its record, or
    # marking the RFC Implemented again would look like a first acceptance.
    kept = {c: dict(v) for c, v in (lock or {}).items() if c in links or c.startswith("CODE-")}
    recorded = 0
    for consumer in links:
        if consumer in ids:
            kept[consumer] = links[consumer]
        elif consumer.startswith("CODE-") and consumer in kept:
            continue  # a criterion added after the code was accepted is a change, not a first record
        elif not ids:
            for up, mark in links[consumer].items():
                if up not in kept.get(consumer, {}):
                    kept.setdefault(consumer, {})[up] = mark
                    recorded += 1
    save_lock(root, kept)
    if ids:
        print(f"trace-check: accepted {', '.join(ids)}")
        return 0
    print(f"trace-check: recorded {recorded} new link(s) in {LOCK_NAME}. Commit it with the documents.")
    changed = [c for c in sorted(links, key=natural) if kept.get(c) != links[c] and
               any(kept[c].get(u) != h for u, h in links[c].items())]
    if changed:
        # Accepting these in bulk would hide the very changes this file exists to show.
        print(f"  not accepted, because what they rely on changed: {', '.join(changed)} -- reread each, then --accept it by name")
    return 0


def impact(root, links, criteria, ids):
    known = set(links) | {u for v in links.values() for u in v}
    tags = test_tags(root)
    for node in ids:
        after = downstream(links, node)
        if node not in known:
            print(f"{node}: nothing cites it, or it is not defined")
            continue
        print(f"{node}: {', '.join(after) if after else 'nothing downstream'}")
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
    modes = [a for a in args if a in ("--accept", "--impact")]
    ids = [a for a in args if re.fullmatch(NODE, a)] if modes else []
    paths = [a for a in args if a not in modes and a not in ids]
    if len(modes) > 1 or len(paths) > 1 or (paths and paths[0].startswith("-")) or (modes == ["--impact"] and not ids):
        print("trace-check: usage: trace-check.py [project-dir] [--accept [ID ...] | --impact ID ...]"
              f"  (got: {' '.join(args)})", file=sys.stderr)
        return 2
    root = Path(paths[0] if paths else ".").resolve()
    # A mistyped path must not read as "nothing to check": a hook or CI job
    # gating on the exit code would pass without checking anything.
    if not root.is_dir():
        print(f"trace-check: error: '{root}' is not a directory", file=sys.stderr)
        return 2
    if not (root / "PRD.md").exists():
        print(f"trace-check: no PRD.md in {root} -- nothing to check yet")
        return 0
    links, criteria = build_links(root)
    if modes:
        return accept(root, links, ids) if modes == ["--accept"] else impact(root, links, criteria, ids)
    prd_ids = check_prd(root)
    features = check_features(root, prd_ids)
    rule_ids = check_rules(root)
    rfcs = check_rfcs(root, features, rule_ids)
    check_index(root, rfcs)
    check_test_plan(root, criteria)
    check_links(root, links, criteria)

    print(f"trace-check: {root}")
    print(f"  {len(prd_ids)} requirements, {len(features)} features, {len(rule_ids)} rules, {len(rfcs)} RFCs")
    for msg in FAILS:
        print(f"  FAIL  {msg}")
    for msg in WARNS:
        print(f"  WARN  {msg}")
    print(f"  {len(FAILS)} failure(s), {len(WARNS)} warning(s)")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
