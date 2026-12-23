"""Generates the small projects that fuzz-trace-check.py edits.

render(seed, knobs) -> (files: {path: text}, tokens: [(token, tag, cls)])
cls: 'must'  = a change of this word must fail
     'free'  = prose nothing rests on (informational)
Structure depends on seed only; knobs change formatting only.
"""
import random
import textwrap

VOCAB = ("export invoice row header column total customer amount currency file line item retry limit "
         "timeout error message format date zone user token session page batch record field value report").split()

KNOBS = {
    "wrap": 0,        # 0 = long lines, else width
    "marker": "-",    # unordered list marker
    "check": " ",     # checkbox state
    "emph": 0,        # 0 none, 1 **word**, 2 `word`, 3 _word_
    "status2": 0,     # variant of the other RFC's status (same class)
    "track": 0,       # variant of tracking column values
    "pad": 0,         # table cell padding
    "dashes": 0,      # length of the dashes in table separators
    "hlevel": 0,      # extra heading depth for requirement headings / criteria sub-headings
    "comment": 0,     # HTML comments appended to lines
    "loose": 0,       # blank lines between list items
    "crlf": 0,
}
KNOB_ALTS = {
    "wrap": [38, 64], "marker": ["*", "+"], "check": ["x"], "emph": [1, 2, 3], "status2": [1, 2], "track": [1],
    "pad": [1], "dashes": [1], "hlevel": [1], "comment": [1], "loose": [1], "crlf": [1],
}


class G:
    def __init__(self, seed, knobs):
        self.r = random.Random(seed)
        self.k = dict(KNOBS, **knobs)
        self.n = 0
        self.tokens = []
        self.sn = 0

    # ---- words
    def w(self, tag, cls="must"):
        self.n += 1
        t = f"{VOCAB[self.n % len(VOCAB)]}{self.n:03d}"
        self.tokens.append((t, tag, cls))
        return t

    def sent(self, tag, cls="must", lo=5, hi=11, stop=True, plain=False):
        n = self.r.randint(lo, hi)
        ws = [self.w(tag, cls) for _ in range(n)]
        self.sn += 1
        e = self.k["emph"]
        if e and n > 2 and not plain:
            i = 1 + self.sn % (n - 1)
            ws[i] = {1: f"**{ws[i]}**", 2: f"`{ws[i]}`", 3: f"_{ws[i]}_"}[e]
        return "The " + " ".join(ws) + ("." if stop else "")

    # ---- layout
    def para(self, text, first="", cont=None, comment_ok=True):
        cont = " " * len(first) if cont is None else cont
        if self.k["comment"] and comment_ok:
            text += " <!-- checked -->"
        width = self.k["wrap"]
        if not width:
            return [first + text]
        words, lines, cur = text.split(" "), [], ""
        # keep "<!-- checked -->" together
        merged = []
        for wd in words:
            if merged and merged[-1].startswith("<!--") and not merged[-1].endswith("-->"):
                merged[-1] += " " + wd
            else:
                merged.append(wd)
        for wd in merged:
            if cur and len(cur) + 1 + len(wd) > width:
                lines.append(cur)
                cur = wd
            else:
                cur = f"{cur} {wd}" if cur else wd
        lines.append(cur)
        return [first + lines[0]] + [cont + l for l in lines[1:]]

    def table(self, header, rows, indent=""):
        p = "  " if self.k["pad"] else " "
        out = [indent + "|" + "|".join(f"{p}{h}{p}" for h in header) + "|"]
        out.append(indent + "|" + "|".join("-----" if self.k["dashes"] else "---" for _ in header) + "|")
        for row in rows:
            out.append(indent + "|" + "|".join(f"{p}{c}{p}" for c in row) + "|")
        return out

    def gap(self):
        return [""] if self.k["loose"] else []

    def track(self, a, b):
        return b if self.k["track"] else a

    def h(self, level, bump=False):
        return "#" * (level + (self.k["hlevel"] if bump else 0))

    def code(self, tag, indent="", cls="must"):
        lang = self.r.choice(["", "json", "text", "sh"])
        body = self.r.choice([
            lambda: [f'{{"{self.w(tag, cls)}": "{self.w(tag, cls)}"}}'],
            lambda: [f"# {self.w(tag, cls)} {self.w(tag, cls)}", f"1. {self.w(tag, cls)}"],
            lambda: [f"| {self.w(tag, cls)} | {self.w(tag, cls)} |"],
            lambda: [f"$ run --{self.w(tag, cls)} {self.w(tag, cls)}", "", f"{self.w(tag, cls)}"],
        ])()
        return [indent + "```" + lang] + [indent + b if b else "" for b in body] + [indent + "```"]

    # ---- PRD
    def req_ids(self):
        style = self.r.choice(["FR", "FR", "FR", "REQ-AREA", "US", "FR+NFR", "FR.sub"])
        self.idstyle = style
        n = self.r.randint(3, 5)
        if style == "REQ-AREA":
            return [f"REQ-AUTH-{i:03d}" for i in range(1, n + 1)]
        if style == "US":
            return [f"US-{i}" for i in range(1, n + 1)]
        if style == "FR+NFR":
            return [f"FR-{i}" for i in range(1, n)] + ["NFR-1"]
        if style == "FR.sub":
            return ["FR-1", "FR-2", "FR-2.1", "FR-2.2", "FR-3"][: max(n, 4)]
        return [f"FR-{i}" for i in range(1, n + 1)]

    def prd(self, ids, cited):
        r, m = self.r, self.k["marker"]
        style = r.choice(["bullet", "bullet", "heading", "heading", "table", "numbered", "boldpara", "boldtitle", "checkbox",
                          "bracket", "plain", "titlebullet"])
        if self.idstyle == "FR.sub" and style in ("table", "boldpara", "boldtitle"):
            style = "bullet"
        self.prd_style = style
        L = ["# Product Requirements: Invoice tool", ""]
        L += self.para(self.sent("prd:intro", "free")) + [""]
        L += ["## Goals", ""] + self.para(self.sent("prd:goals", "free"), f"{m} ") + [""]
        sec = r.choice(["## Functional requirements", "## Requirements", "## 3. Functional Requirements"])
        L += [sec, ""]
        cls = lambda i: "must" if i in cited else "free"
        if style == "table":
            hdr = r.choice([["ID", "Requirement", "Priority", "Status"], ["ID", "Requirement", "Notes", "Owner"],
                            ["ID", "Description", "Priority", "Notes", "Status", "Release"], ["ID", "Requirement"]])
            rows = []
            for n, i in enumerate(ids):
                row = []
                for c in hdr:
                    if c == "ID":
                        row.append(r.choice([i, f"**{i}**"]) if n == 0 else (rows[0][0].replace(ids[0], i)))
                    elif c in ("Requirement", "Description"):
                        row.append(self.sent(f"prd:table:{c}", cls(i)))
                    elif c == "Notes":
                        row.append(self.sent("prd:table:Notes", cls(i), 2, 4))
                    elif c == "Priority":
                        row.append("Must")
                    elif c == "Status":
                        row.append(self.track("Planned", "Done"))
                    elif c == "Owner":
                        row.append(self.track("ana", "ben"))
                    elif c == "Release":
                        row.append(self.track("v1", "v2"))
                rows.append(row)
            L += self.table(hdr, rows) + [""]
        else:
            sub_indent = ""
            for n, i in enumerate(ids):
                c = cls(i)
                is_sub = "." in i.split("-")[-1]
                extras = r.sample(["cont", "nested", "code", "para2", "table"], r.randint(0, 2))
                if style == "heading":
                    lvl = 4 if is_sub else 3
                    L += [f"{self.h(lvl, True)} {i}: {self.sent('prd:heading:title', c, 2, 4, stop=False)[4:]}", ""]
                    L += self.para(self.sent("prd:heading:body", c)) + [""]
                    if "nested" in extras:
                        for _ in range(2):
                            L += self.para(self.sent("prd:heading:bullets", c), f"{m} ")
                            L += self.gap()
                        L += [""] if L[-1] else []
                    if "code" in extras:
                        L += self.code("prd:heading:code", "", c) + [""]
                    if "table" in extras:
                        hdr = r.choice([["Field", "Type"], ["Code", "Status"], ["Role", "Owner"]])
                        L += self.table(hdr, [[self.w(f"prd:heading:table:{'/'.join(hdr)}", c) for _ in hdr] for _ in range(2)]) + [""]
                    if "para2" in extras:
                        L += self.para("**Why**: " + self.sent("prd:heading:para2", c)) + [""]
                    continue
                ind = "  " if (is_sub and style in ("bullet", "checkbox", "bracket", "plain", "titlebullet")) else ("   " if is_sub else "")
                lab = self.r.choice(["**{}**: ", "**{}**: ", "**{}:** ", "**{}** (Must): ", "**{}** — ", "**{}** - ", "**{}.** "]).format(i)
                if style == "bullet":
                    first = f"{ind}{m} {lab}"
                elif style == "numbered":
                    first = f"{ind}{n + 1}. **{i}**: "
                elif style == "checkbox":
                    first = f"{ind}{m} [{self.k['check']}] **{i}**: "
                elif style == "bracket":
                    first = f"{ind}{m} [{i}] "
                elif style == "plain":
                    first = f"{ind}{m} {i}: "
                elif style == "boldpara":
                    first = lab if "(Must)" not in lab else f"**{i}**: "
                elif style == "boldtitle":
                    L += [f"**{i}: {self.sent('prd:boldtitle:title', c, 2, 3, stop=False, plain=True)[4:]}**", ""]
                    L += self.para(self.sent("prd:boldtitle:body", c)) + [""]
                    continue
                elif style == "titlebullet":
                    first = f"{ind}{m} **{i}**: "
                    L += [first + self.sent("prd:titlebullet:title", c, 2, 3, stop=False)[4:], ""]
                    L += self.para(self.sent("prd:titlebullet:body", c), ind + "  ") + [""]
                    continue
                if style == "boldpara":
                    L += self.para(self.sent("prd:boldpara", c), first, "") + [""]
                    if r.random() < 0.25:
                        L += self.table(["Case", "Code"], [[self.w("prd:boldpara:table-after", c) for _ in "ab"] for _ in "ab"]) + [""]
                    continue
                cont = ind + " " * (3 if style == "numbered" else 2)
                L += self.para(self.sent(f"prd:{style}:line", c), first, cont)
                if "nested" in extras:
                    for _ in range(2):
                        L += self.para(self.sent(f"prd:{style}:nested", c), f"{cont}{m} ")
                if "code" in extras:
                    L += [""] + self.code(f"prd:{style}:code", cont, c)
                if "para2" in extras:
                    L += [""] + self.para(self.sent(f"prd:{style}:para2", c), cont)
                if "table" in extras:
                    hdr = r.choice([["Field", "Type"], ["Code", "Status"]])
                    L += [""] + self.table(hdr, [[self.w(f"prd:{style}:table:{'/'.join(hdr)}", c) for _ in hdr] for _ in range(2)], cont)
                if style in ("bullet", "numbered") and not extras and r.random() < 0.2 and not is_sub and self.idstyle != "FR.sub":
                    L += [""] + self.table(["Case", "Code"], [[self.w(f"prd:{style}:table-after", c) for _ in "ab"] for _ in "ab"])
                    extras = ["table"]
                nxt_sub = n + 1 < len(ids) and "." in ids[n + 1].split("-")[-1]
                if ("code" in extras or "para2" in extras or "table" in extras) and not nxt_sub:
                    L += [""]
                elif not nxt_sub or "code" in extras or "para2" in extras or "table" in extras:
                    L += self.gap()
            if L[-1]:
                L += [""]
        if r.random() < 0.35:
            L += ["## Traceability", ""]
            L += self.table(["Requirement", "RFC", "Tested"], [[i, self.track("RFC-001", "RFC-002"), self.track("no", "yes")] for i in ids]) + [""]
        L += ["## Out of scope", ""] + self.para(self.sent("prd:outofscope", "free")) + [""]
        return L

    # ---- RFC
    def cite(self, ids, feats=None):
        """Lines that cite ids, and whether the citation sits in the criteria (returned as suffix)."""
        r, m = self.r, self.k["marker"]
        styles = ["line", "line", "colon-in", "bullet", "list", "implements", "section", "prose", "plain", "links", "paren", "criterion"]
        nums = [i.rsplit("-", 1) for i in ids]
        consecutive = len(ids) >= 2 and len({h for h, _ in nums}) == 1 and all(x.isdigit() for _, x in nums) and \
            [int(x) for _, x in nums] == list(range(int(nums[0][1]), int(nums[0][1]) + len(ids)))
        if consecutive:
            styles += ["range", "range", "short"]
        s = r.choice(styles)
        self.cite_styles.append(s)
        j = ", ".join(ids)
        suffix = ""
        if s == "line":
            L = self.para(f"**Requirements**: {j}", comment_ok=False)
        elif s == "colon-in":
            L = self.para(f"**Requirements:** {j}", comment_ok=False)
        elif s == "bullet":
            L = [f"{m} **Author**: sam"] + self.para(f"**Requirements**: {j}", f"{m} ", comment_ok=False) + [f"{m} **Created**: 2026-11-0{self.track(1, 2)}"]
        elif s == "list":
            L = ["**Requirements**:", ""] + [f"{m} {i}" for i in ids]
        elif s == "implements":
            L = self.para(f"**Implements**: {j}", comment_ok=False)
        elif s == "section":
            L = ["## Requirements", ""] + [f"{m} {i}" for i in ids]
        elif s == "prose":
            L = self.para(f"This RFC implements {' and '.join(ids)}.", comment_ok=False)
        elif s == "plain":
            L = self.para(f"Requirements: {j}", comment_ok=False)
        elif s == "links":
            L = self.para("**Requirements**: " + ", ".join(f"[{i}](../PRD.md#{i.lower()})" for i in ids), comment_ok=False)
        elif s == "paren":
            L = self.para("**Requirements**: " + ", ".join(f"{i} ({self.w('rfc:cite-gloss', 'free')})" for i in ids), comment_ok=False)
        elif s == "range":
            L = [f"**Requirements**: {ids[0]} {r.choice(['to', 'through', '-', '–'])} {ids[-1]}"]
        elif s == "short":
            tail = [x for _, x in nums[1:]]
            L = [f"**Requirements**: {ids[0]}, " + (" and ".join([", ".join(tail[:-1]), tail[-1]]) if len(tail) > 1 else tail[0])]
        elif s == "criterion":
            L, suffix = [], f" ({j})"
        if feats is not None:
            L += ["", f"**Features**: {', '.join(feats)}"]
        return L, suffix

    def criterion_extras(self, tag, cont, c):
        """Lines nested under one criterion."""
        r, m = self.r, self.k["marker"]
        L = []
        for e in r.sample(["nested", "nestednum", "code", "code0", "table", "table0", "gwt", "cont2"], r.choice([0, 0, 1, 1, 2])):
            if e == "nested":
                for _ in range(2):
                    L += self.para(self.sent(f"{tag}:nested-bullets", c), f"{cont}{m} ")
            elif e == "nestednum":
                for n in range(2):
                    L += self.para(self.sent(f"{tag}:nested-numbers", c), f"{cont}{n + 1}. ")
            elif e == "code":
                L += self.gap() + self.code(f"{tag}:code-indented", cont, c)
            elif e == "code0":
                L += [""] + self.code(f"{tag}:code-unindented", "", c) + [""]
            elif e in ("table", "table0"):
                hdr = r.choice([["Input", "Expected"], ["Case", "Status"], ["Status", "Meaning"], ["#", "Request", "Status"],
                                ["File", "Result"], ["Field", "Owner"], ["Code", "State"], ["ID", "Example", "Date"],
                                ["Input", "Release"], ["Method", "Path", "Status"]])
                rows = []
                for n in range(2):
                    rows.append([str(n + 1) if h in ("#", "ID") else self.w(f"{tag}:{e}:{'/'.join(hdr)}:{h}", c) for h in hdr])
                L += [""] + self.table(hdr, rows, cont if e == "table" else "") + [""]
            elif e == "gwt":
                L += self.para("**When** " + self.sent(f"{tag}:when", c)[4:], cont) + self.para("**Then** " + self.sent(f"{tag}:then", c)[4:], cont)
            elif e == "cont2":
                L += [""] + self.para(self.sent(f"{tag}:second-paragraph", c), cont)
        while L and not L[-1]:
            L.pop()
        return L

    def criteria(self, built, start=1, suffix="", count=None, level=2):
        """(lines, numbers used). One block of criteria in a random style."""
        r, m = self.r, self.k["marker"]
        c = "must" if built else "free"
        style = r.choice(["num", "num", "num", "paren", "check-num", "check-ac", "bold-num", "ac", "ac-plain", "table", "table",
                          "bullets", "checkboxes", "headings"])
        self.crit_styles.append(style)
        tag = f"crit:{style}"
        count = count or r.randint(2, 4)
        L, nums = [], []
        if r.random() < 0.3:
            L += self.para(self.sent(f"{tag}:intro-paragraph", c)) + [""]
        if style == "table":
            hdr = r.choice([["#", "Criterion", "Status"], ["ID", "Criterion", "Verified"], ["AC", "Given", "When", "Then", "Notes"],
                            ["No.", "Acceptance criterion", "Owner"], ["Criterion", "Description", "Expected"], ["#", "Criterion"],
                            ["Nr", "Criterion", "Expected result", "Tested"], ["Test", "Expectation"], ["AC", "Criterion", "Priority", "Covered by"]])
            form = r.choice(["{}", "AC-{}", "**AC-{}**", "{}."]) if hdr[0] not in ("#", "No.", "Nr") else "{}"
            rows = []
            for n in range(start, start + count):
                row = [form.format(n)]
                for h in hdr[1:]:
                    if h in ("Status", "Verified", "Owner", "Tested", "Covered by"):
                        row.append(self.track("no", "yes"))
                    elif h == "Priority":
                        row.append("Must")
                    else:
                        row.append(self.sent(f"{tag}:{'/'.join(hdr)}:{h}", c, 3, 6) + (suffix if n == start and h == hdr[1] else ""))
                rows.append(row)
                nums.append(str(n))
            L += self.table(hdr, rows)
        elif style == "headings":
            for n in range(start, start + count):
                L += [f"{self.h(level + 1, True)} AC-{n}: {self.sent(tag + ':title', c, 2, 3, stop=False)[4:]}", ""]
                L += self.para(self.sent(tag + ":body", c) + (suffix if n == start else "")) + [""]
                self.hnums.append(str(n))
            L.pop()
        else:
            for n in range(start, start + count):
                first = {"num": f"{n}. ", "paren": f"{n}) ", "check-num": f"{m} [{self.k['check']}] {n}. ",
                         "check-ac": f"{m} [{self.k['check']}] **AC-{n}**: ", "bold-num": f"**{n}.** ", "ac": f"{m} **AC-{n}**: ",
                         "ac-plain": f"AC-{n}: ", "bullets": f"{m} ", "checkboxes": f"{m} [{self.k['check']}] "}[style]
                cont = "" if style in ("bold-num", "ac-plain") else " " * (len(first) if style in ("num", "paren") else 2)
                text = self.sent(f"{tag}:line", c) + (suffix if n == start else "")
                if style in ("bold-num", "ac-plain"):
                    L += self.para(text, first, "") + [""]
                    nums.append(str(n))
                    continue
                L += self.para(text, first, cont)
                ex = self.criterion_extras(tag, cont, c)
                L += ex
                L += [""] if (ex and ("" in ex or self.k["loose"])) else self.gap()
                if style not in ("bullets", "checkboxes"):
                    nums.append(str(n))
            while L and not L[-1]:
                L.pop()
        if r.random() < 0.3:
            L += [""] + self.para(self.sent(f"{tag}:closing-paragraph", c))
        return L, nums

    def rfc(self, num, title, ids, built, feats=None, dep=None):
        r, m = self.r, self.k["marker"]
        L = [f"# RFC-{num}: {title}", ""]
        self.hnums = []
        cite, suffix = self.cite(ids, feats)
        L += cite
        if dep or feats is not None:
            L += ["", f"**Depends on**: {dep or 'none'}"]
        L += ["", "## Overview", ""] + self.para(self.sent("rfc:overview", "free")) + [""]
        if r.random() < 0.5:
            L += ["## Design", ""] + self.para(self.sent("rfc:design", "free")) + [""] + self.code("rfc:design-code", "", "free") + [""]
        shape = r.choice(["one", "one", "one", "subheads", "two-sections", "parts"])
        self.shapes.append(shape)
        nums = []
        if shape == "one":
            head = r.choice(["## Acceptance criteria", "## Acceptance Criteria", "## 5. Acceptance Criteria", "### Acceptance criteria"])
            a, n1 = self.criteria(built, 1, suffix, level=head.count("#"))
            L += [head, ""] + a + [""]
            nums = n1
        elif shape == "subheads":
            a, n1 = self.criteria(built, 1, suffix)
            b, n2 = self.criteria(built, len(n1) + len(self.hnums) + 1, level=3)
            L += ["## Acceptance criteria", ""] + a + ["", f"{self.h(3, True)} Edge cases", ""] + b + [""]
            nums = n1 + n2
        elif shape == "two-sections":
            a, n1 = self.criteria(built, 1, suffix)
            b, n2 = self.criteria(built, len(n1) + len(self.hnums) + 1)
            L += ["## Acceptance criteria", ""] + a + ["", "## Rollout", ""] + self.para(self.sent("rfc:rollout", "free")) + [""]
            L += ["## Acceptance criteria for errors", ""] + b + [""]
            nums = n1 + n2
        else:
            a, n1 = self.criteria(built, 1, suffix, level=3)
            b, n2 = self.criteria(built, len(n1) + len(self.hnums) + 1, level=3)
            L += ["## Part A: reading", ""] + self.para(self.sent("rfc:partA", "free")) + ["", "### Acceptance criteria", ""] + a + [""]
            L += ["## Part B: writing", ""] + self.para(self.sent("rfc:partB", "free")) + ["", "### Acceptance criteria", ""] + b + [""]
            nums = n1 + n2
        L += ["## Open questions", ""] + self.para(self.sent("rfc:open-questions", "free"), f"{m} ") + [""]
        return L, nums

    def index(self, rfcs):
        r = self.r
        style = r.choice(["min", "full", "links", "bold"])
        hdr = {"min": ["RFC", "Status"], "full": ["RFC", "Title", "Status", "Owner"], "links": ["RFC", "Title", "Status"], "bold": ["RFC", "Status", "Notes"]}[style]
        rows = []
        for num, title, status in rfcs:
            name = {"links": f"[RFC-{num}](RFCs/RFC-{num}-{title.replace(' ', '-')}.md)", "bold": f"**RFC-{num}**"}.get(style, f"RFC-{num}")
            row = []
            for h in hdr:
                row.append({"RFC": name, "Title": title, "Status": status, "Owner": self.track("ana", "ben"), "Notes": self.track("", "see chat")}[h])
            rows.append(row)
        return ["# RFCs", ""] + self.table(hdr, rows) + [""]


BUILT = ["Implemented", "Implemented", "Reviewed", "Done", "✅ Implemented", "**Implemented**", "Shipped", "Merged", "Complete"]
OTHER = [("Not started", "Draft", "Planned"), ("In progress", "In progress", "Changes requested"), ("Implemented", "Done", "Reviewed"),
         ("Not started", "In progress", "Proposed")]


def render(seed, knobs=None):
    g = G(seed, knobs or {})
    r = g.r
    g.cite_styles, g.crit_styles, g.shapes = [], [], []
    ids = g.req_ids()
    with_features = r.random() < 0.3
    with_tests = r.random() < 0.3
    with_rules = r.random() < 0.25
    # split of requirements over two RFCs; one may stay uncited
    k = r.randint(1, len(ids) - 1)
    ids1, ids2 = ids[:k], ids[k:]
    if not with_features and len(ids2) > 1 and r.random() < 0.4:
        ids2 = ids2[:-1]
    cited = set(ids1) | set(ids2)
    if g.idstyle == "FR.sub":
        # citing a parent or a child links the family (documented)
        fam = {i for i in ids for c in cited if i.startswith(c + ".") or c.startswith(i + ".")}
        cited |= fam
    if with_features:
        cited = set(ids)
    files = {}
    files["PRD.md"] = g.prd(ids, cited)
    st1 = r.choice(BUILT)
    st2 = r.choice(OTHER)
    status2 = st2[g.k["status2"]]
    built2 = st2[0] == "Implemented"
    feats1 = feats2 = None
    if with_features:
        rows = []
        feats1, feats2 = [], []
        for n, i in enumerate(ids):
            fid = f"F{n + 1}"
            (feats1 if i in ids1 else feats2).append(fid)
            rows.append([fid, g.sent("feature:row", "must", 3, 6), "Must", i, "Planned"])
        files["FEATURES.md"] = ["# Features", "", "## Must have", ""] + g.table(["ID", "Feature", "Priority", "Source", "Status"], rows) + [""]
    if with_rules:
        m = g.k["marker"]
        files["RULES.md"] = ["# Rules", ""] + g.para(g.sent("rule:line", "free"), f"{m} **SEC-1**: ") + g.para(g.sent("rule:line", "free"), f"{m} **SEC-2**: ") + [""]
    t1, t2 = "Export", "Limits"
    a, n1 = g.rfc("001", t1, ids1, True, feats1)
    b, n2 = g.rfc("002", t2, ids2, built2, feats2, "RFC-001" if r.random() < 0.5 else None)
    files[f"RFCs/RFC-001-{t1}.md"] = a
    files[f"RFCs/RFC-002-{t2}.md"] = b
    files["RFCS.md"] = g.index([("001", t1, st1), ("002", t2, status2)])
    if with_tests:
        L = ["# Test strategy", ""]
        for num, nums in (("001", n1), ("002", n2)):
            if nums:
                L += [f"## RFC-{num}", ""] + g.table(["Criterion", "Test", "Level"], [[n, f"test_{num}_{n}", "unit"] for n in nums]) + [""]
        files["TEST-STRATEGY.md"] = L
    nl = "\r\n" if g.k["crlf"] else "\n"
    out = {p: nl.join(l) + nl for p, l in files.items()}
    meta = {"prd": g.prd_style, "ids": g.idstyle, "cite": g.cite_styles, "crit": g.crit_styles, "shape": g.shapes,
            "st1": st1, "st2": status2, "features": with_features, "tests": with_tests}
    return out, g.tokens, meta
