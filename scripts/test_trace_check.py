"""Tests for trace-check.py. Run from the repo root:  python3 -m unittest discover scripts"""
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "trace-check.py"
CODE = compile(SCRIPT.read_text(encoding="utf-8"), str(SCRIPT), "exec")
TEMP = tempfile.TemporaryDirectory()


def project(files):
    root = Path(tempfile.mkdtemp(dir=TEMP.name))
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(content).lstrip(), encoding="utf-8")
    return root


def run(root, *args):
    """Exit code and output. Every run executes the script afresh, but in this process: starting Python
    each time took most of the suite's time. test_started_as_a_command starts it the way a user does."""
    out, argv = io.TextIOWrapper(io.BytesIO(), encoding="utf-8"), sys.argv
    sys.argv = [str(SCRIPT), str(root), *args]
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            exec(CODE, {"__name__": "__main__", "__file__": str(SCRIPT)})
    except SystemExit as stop:
        code = stop.code or 0
    finally:
        sys.argv = argv
    out.flush()
    return code, out.buffer.getvalue().decode("utf-8")


def edit(root, name, old, new):
    text = (root / name).read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {name}"
    (root / name).write_text(text.replace(old, new, 1), encoding="utf-8")


def git(root, *args):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], check=True, capture_output=True)


CLEAN = {
    "PRD.md": """
        # PRD
        ## Product Type
        service/API -- skipped: accessibility, responsive design (no UI)
        ## Functional Requirements
        - **FR-1**: Create a short link
        - **FR-2**: Redirect to the original URL
        ## Non-Functional Requirements
        - **NFR-1**: Redirect p95 below 100 ms
        - **NFR-2**: Validate all input
        """,
    "PRD-REVIEW.md": "# Review\n",
    "FEATURES.md": """
        # Features
        ## Links
        | ID | Feature | Priority | Source | Complexity | Acceptance Criteria |
        |----|---------|----------|--------|------------|---------------------|
        | F1 | Create link | Must | FR-1 | Low | returns a code |
        | F2 | Redirect | Must | FR-2, NFR-1 | Low | p95 < 100 ms |
        | F3 | QR codes | Won't | -- | Low | -- |
        """,
    "RULES.md": """
        # Rules
        - **SEC-1**: Validate all input (NFR-2)
        - **ARCH-1**: Layered architecture
        """,
    "RFCs/RFC-001-Core.md": """
        # RFC-001: Core
        **Features**: F1
        **Depends on**: none
        **Rules**: ARCH-1, SEC-1

        ## Acceptance criteria

        1. A valid URL returns 201
        """,
    "RFCs/RFC-002-Redirect.md": """
        # RFC-002: Redirect
        **Features**: F2
        **Depends on**: RFC-001
        **Rules**: SEC-1

        ## Acceptance criteria

        1. A known code redirects
        """,
    "RFCS.md": """
        | RFC | Title | Depends on | Status |
        |-----|-------|------------|--------|
        | RFC-001 | Core | none | Reviewed -- PASS |
        | RFC-002 | Redirect | RFC-001 | Not started |
        """,
    "TEST-STRATEGY.md": "## RFC-001: Core\n",
    "reviews/REVIEW-RFC-001.md": "# Review of RFC-001\n",
}


class TraceCheckTest(unittest.TestCase):
    def test_consistent_project_passes(self):
        code, out = run(project(CLEAN))
        self.assertEqual(code, 0, out)
        self.assertIn("0 failure(s), 1 warning(s)", out)
        self.assertIn("no trace-lock.json", out)

    def test_no_prd_is_not_an_error(self):
        code, out = run(project({"README.md": "hi"}))
        self.assertEqual(code, 0, out)
        self.assertIn("nothing to check", out)

    def test_requirements_in_tables_bullets_and_headings_all_count(self):
        files = dict(CLEAN)
        files["PRD.md"] = files["PRD.md"].replace("- **FR-2**", "### FR-2:")
        files["PRD.md"] += "\n| ID | Requirement |\n|---|---|\n| FR-9 | Table-defined requirement |\n"
        files["FEATURES.md"] += "| F9 | From the table | Could | FR-9 | Low | x |\n"
        code, out = run(project(files))
        self.assertNotIn("does not define", out)
        self.assertNotIn("FR-2 is not covered", out)

    def test_features_can_hand_an_nfr_to_the_rules_before_rules_exist(self):
        # /extract-features runs before /generate-rules, so RULES.md cannot carry the NFR yet.
        files = {k: v for k, v in CLEAN.items() if k == "PRD.md" or k == "FEATURES.md"}
        code, out = run(project(files))
        self.assertIn("NFR-2 (PRD.md) is not covered", out)
        files["FEATURES.md"] += "\nNFR-2: carried by RULES.md, not a feature.\n"
        code, out = run(project(files))
        self.assertNotIn("NFR-2 (PRD.md) is not covered", out)
        files["FEATURES.md"] += "| F4 | Mentions RULES.md in a row | Could | NFR-1 | Low | NFR-9 RULES.md |\n"
        self.assertNotIn("FR-1 (PRD.md) is not covered", run(project(files))[1])

    def test_a_path_that_is_not_a_directory_is_a_usage_error(self):
        # A typo must not pass a CI gate as "nothing to check".
        missing = project({}) / "does-not-exist"
        result = subprocess.run([sys.executable, str(SCRIPT), str(missing)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("is not a directory", result.stderr)

    def test_help_and_unknown_options(self):
        result = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 0)
        self.assertIn("Usage:", result.stdout)
        result = subprocess.run([sys.executable, str(SCRIPT), "--strict"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(result.returncode, 2)

    def test_every_seeded_defect_is_reported(self):
        files = dict(CLEAN)
        files["PRD.md"] += "- **FR-3**: List links\n- **FR-3**: Duplicate definition\n"
        files["FEATURES.md"] += "| F4 | Orphan | Must | FR-1 | Low | x |\n| F5 | Bad source | Should | FR-9 | Low | x |\n| F2 | Duplicate | Could | FR-2 | Low | x |\n"
        files["RULES.md"] += "- **ARCH-1**: Duplicate rule\n"
        files["RFCs/RFC-001-Core.md"] = "**Features**: F1, F9\n**Depends on**: RFC-002\n**Rules**: SEC-7\n"
        files["RFCs/RFC-003-Nodeps.md"] = "**Features**: F2\n"
        files["RFCS.md"] = "| RFC | Status |\n|---|---|\n| RFC-001 | Reviewed |\n| RFC-002 | Implemented |\n| RFC-004 | Not started |\n"
        del files["reviews/REVIEW-RFC-001.md"]
        files["reviews/README.md"] = "# Reviews\n"
        code, out = run(project(files))
        self.assertEqual(code, 1, out)
        for expected in [
            "FAIL  PRD.md: requirement FR-3 is defined more than once",
            "FAIL  FR-3 (PRD.md) is not covered by any feature",
            "FAIL  FEATURES.md: duplicate feature ID F2",
            "FAIL  FEATURES.md: cites FR-9, which PRD.md does not define",
            "FAIL  RULES.md: rule ARCH-1 is defined more than once",
            "FAIL  RFC-001-Core.md: cites F9, which FEATURES.md does not define",
            "FAIL  RFC-001-Core.md: cites rule SEC-7, which RULES.md does not define",
            "FAIL  RFC-001-Core.md: depends on RFC-002, which is not lower-numbered",
            "FAIL  RFC-003-Nodeps.md: no '**Depends on**:' line",
            "FAIL  F4 (Must have) is not assigned to any RFC",
            "FAIL  RFCS.md does not list RFC-003",
            "FAIL  RFCS.md lists RFC-004, which has no file in RFCs/",
            "FAIL  RFCS.md marks RFC-001 as Reviewed, but reviews/REVIEW-RFC-001.md does not exist",
            "no review record for RFC-002 (/review-rfc)",
        ]:
            self.assertIn(expected, out)

    def test_coverage_counts_feature_rows_not_summary_tables(self):
        files = dict(CLEAN)
        files["PRD.md"] += "- **FR-3**: List links\n"
        # FR-3 appears in a coverage summary and on a removed feature, but no live feature cites it.
        files["FEATURES.md"] += (
            "| F4 | Old list view [REMOVED] | Should | FR-3 | Low | -- |\n"
            "\n## Requirement Coverage\n\n| Requirement | Features |\n|---|---|\n"
            "| FR-1 | F1 |\n| FR-2 | F2 |\n| FR-3 | F1 |\n"
        )
        code, out = run(project(files))
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL  FR-3 (PRD.md) is not covered by any feature", out)

    def test_index_tables_repeating_ids_are_references_not_duplicates(self):
        files = dict(CLEAN)
        # Bullet definitions plus an index table that lists the same rule IDs
        files["RULES.md"] += "\n## Index\n\n| Rule | Topic |\n|---|---|\n| SEC-1 | input |\n| ARCH-1 | layers |\n"
        # Requirements defined in a table, then repeated in a coverage table
        files["PRD.md"] = (
            "## Product Type\nservice/API\n\n"
            "| ID | Requirement |\n|---|---|\n| FR-1 | Create |\n| FR-2 | Redirect |\n| NFR-1 | p95 |\n| NFR-2 | Validate |\n\n"
            "## Coverage\n\n| ID | Covered by |\n|---|---|\n| FR-1 | F1 |\n| FR-2 | F2 |\n"
        )
        code, out = run(project(files))
        self.assertEqual(code, 0, out)
        self.assertIn("4 requirements, 3 features, 2 rules", out)

    def test_each_defect_fails_under_its_own_message(self):
        """One defect at a time, so none can hide behind another, with the label: a warning would not stop CI."""
        blocker = "\n## Follow-ups\n\n- **(blocking)** RFC-001: crashes on an empty body\n"
        cases = [
            ("FEATURES.md", "| F3 | QR codes | Won't |", "| F2 | QR codes | Won't |", "duplicate feature ID F2"),
            ("FEATURES.md", "| F1 | Create link | Must |", "| F1 | Create link | Soon |", "F1 has no MoSCoW priority"),
            ("FEATURES.md", "| ID | Feature |", "| No | Feature |", "no feature tables with an ID column"),
            ("RFCs/RFC-001-Core.md", "**Features**: F1", "Covers F1", "no '**Features**:' line"),
            ("RFCs/RFC-001-Core.md", "**Depends on**: none", "", "no '**Depends on**:' line"),
            ("RFCs/RFC-001-Core.md", "**Depends on**: none", "**Depends on**: RFC-009", "depends on RFC-009, which does not exist"),
            ("RFCs/RFC-001-Core.md", "**Depends on**: none", "**Depends on**: RFC-001", "is not lower-numbered"),
            ("RFCs/RFC-001-Core.md", "2. An invalid", "1. An invalid", "two criteria are numbered 1"),
            ("TEST-STRATEGY.md", "| 2 |", "| 1 |", "no row for RFC-001 criteria 2"),
            ("TEST-STRATEGY.md", "| 2 |", "| 2, 9 |", "criterion 9, which does not exist"),
        ]
        for name, old, new, message in cases:
            with self.subTest(message):
                root = built_project()
                self.assertEqual(run(root)[0], 0)
                edit(root, name, old, new)
                code, out = run(root)
                self.assertEqual(code, 1, out)
                self.assertTrue(any(line.startswith("  FAIL") and message in line for line in out.splitlines()), out)
        root = built_project()
        with (root / "RFCS.md").open("a", encoding="utf-8") as f:
            f.write(blocker)
        self.assertIn("FAIL  RFCS.md marks RFC-001 as Reviewed while a (blocking) follow-up", run(root)[1])
        edit(root, "RFCS.md", "**(blocking)**", "**[CLOSED 2026-01-02] (blocking)**")
        self.assertEqual(run(root)[0], 0)

    def test_missing_index_and_two_files_for_one_rfc(self):
        root = built_project()
        (root / "RFCs/RFC-001-Again.md").write_text((root / "RFCs/RFC-001-Core.md").read_text(encoding="utf-8"), encoding="utf-8")
        self.assertIn("FAIL  RFCs/: two files claim RFC-001", run(root)[1])
        (root / "RFCS.md").unlink()
        self.assertIn("FAIL  RFCs exist but the RFCS.md index does not", run(root)[1])

    def test_a_blocking_follow_up_reopens_an_rfc_nobody_reviewed(self):
        root = built_project()
        (root / "reviews/REVIEW-RFC-001.md").unlink()
        edit(root, "RFCS.md", "Reviewed -- PASS", "Changes requested")
        self.assertIn("FAIL  RFCS.md marks RFC-001 as Changes requested, but reviews/", run(root)[1])
        with (root / "RFCS.md").open("a", encoding="utf-8") as f:
            f.write("\n## Follow-ups\n\n- **(blocking)** RFC-001: crashes on an empty body\n")
        self.assertEqual(run(root)[0], 0, run(root)[1])

    def test_documents_written_without_the_prompts(self):
        rfc = "# RFC-001\n**Requirements**: REQ-1\n\n## Acceptance criteria\n\n1. Writes a CSV\n"
        root = project({"PRD.md": "# Export\n### REQ-1: Export\nInvoices can be exported.\n### REQ-2: Dates\nISO dates.\n",
                        "RFCs/RFC-001-Export.md": rfc, "RFCS.md": "| RFC | Status |\n|---|---|\n| RFC-001 | Shipped |\n"})
        code, out = run(root)
        self.assertEqual(code, 0, out)
        self.assertIn("INFO  no FEATURES.md or RULES.md, so only", out)
        self.assertNotIn("/verify-prd", out)  # no advertising to someone who uses only the check
        run(root, "--accept")
        edit(root, "PRD.md", "can be exported", "cannot be exported")
        edit(root, "RFCs/RFC-001-Export.md", "a CSV", "an XLSX")
        out = run(root)[1]
        self.assertIn("FAIL  REQ-1 in PRD.md was reworded after RFC-001 was", out)
        self.assertIn("FAIL  RFC-001 is marked as built", out)

    def test_a_built_rfc_it_cannot_follow_never_passes(self):
        """Slightly different documents: either the edit is seen, or the check failed before it."""
        rfc = "# RFC-001\n{0}\n\n## Acceptance criteria\n\n1. One row per line item\n"
        index = "| RFC | Status |\n|---|---|\n| RFC-001 | Implemented |\n"
        rfc_file = "RFCs/RFC-001-Export.md"
        seen, refused = "seen", "refused"
        cases = [
            ("**Requirement**: FR-1", index, seen),
            ("**Implements**: FR-1", index, seen),
            ("**Requirements**: FR-0 to FR-2", index, seen),
            ("## Requirements\n- FR-1", index, seen),
            ("Builds FR-1", index, refused),
            ("**Requirements**: FR-1", index.replace("Status", "State"), seen),
            ("**Requirements**: FR-1", "| # | RFC | Status |\n|---|---|---|\n| 1 | RFC-001 | Implemented |\n", seen),
            ("**Requirements**: FR-1", "- RFC-001: Implemented\n", refused),
        ]
        for header, rfcs, wanted in cases:
            for name, old, new in (("PRD.md", "CSV", "XLSX"), (rfc_file, "One row", "Two rows")):
                with self.subTest(f"{header!r} {rfcs!r} {name}"):
                    root = project({"PRD.md": "# P\n- **FR-0**: a\n- **FR-1**: Export as CSV\n- **FR-2**: b\n", rfc_file: rfc.format(header), "RFCS.md": rfcs})
                    code, out = run(root)
                    self.assertEqual(code, 1 if wanted == refused else 0, out)
                    if wanted == seen:
                        run(root, "--accept")
                        edit(root, name, old, new)
                        self.assertEqual(run(root)[0], 1, run(root)[1])
        for text in ("**Acceptance criteria**\n\n1. One row\n", "## Acceptance criteria\n"):
            root = project({"PRD.md": "# P\n- **FR-1**: x\n", rfc_file: "# RFC-001\n**Requirements**: FR-1\n\n" + text, "RFCS.md": index})
            self.assertEqual(run(root)[0], 1)

    def test_the_readme_shows_what_its_demo_prints(self):
        top = SCRIPT.parent.parent
        if not (top / "README.md").exists():
            self.skipTest("only in the repository")
        root = Path(tempfile.mkdtemp(dir=TEMP.name)) / "td"
        shutil.copytree(top / "examples/todo-cli", root)
        run(root, "--accept")
        edit(root, "PRD.md", "It is not an error to mark", "It is an error to mark")
        printed = [line.strip() for line in run(root)[1].splitlines()]
        for name in ("README.md", "site/index.html"):
            text = (top / name).read_text(encoding="utf-8")
            shown = text[text.index("FAIL  FR-3 in PRD.md was reworded"):]
            for line in re.split(r"```|</pre>", shown)[0].strip().splitlines():
                self.assertIn(line.strip(), printed, name)

    def test_ids_it_does_not_follow_are_named(self):
        code, out = run(project({"PRD.md": "# PRD\n### EXP-1: Export\nx\n### EXP-2: Import\ny\n"}))
        self.assertEqual(code, 1, out)
        self.assertIn("it has EXP-1, EXP-2, a prefix this check does not follow", out)
        code, out = run(project({"PRD.md": "# PRD\n- **FR-1**: x\n- **EXP-2**: y\n"}))
        self.assertIn("WARN  PRD.md: EXP-2 are not followed", out)

    def test_an_id_twice_in_one_table_is_a_duplicate(self):
        files = dict(CLEAN)
        files["RULES.md"] = "| ID | Rule |\n|---|---|\n| SEC-1 | a |\n| ARCH-1 | b |\n| SEC-1 | c |\n"
        code, out = run(project(files))
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL  RULES.md: rule SEC-1 is defined more than once", out)

    def test_changes_requested_needs_a_review_record(self):
        files = dict(CLEAN)
        files["RFCS.md"] = CLEAN["RFCS.md"].replace("| RFC-002 | Redirect | RFC-001 | Not started |",
                                                    "| RFC-002 | Redirect | RFC-001 | Changes requested |")
        code, out = run(project(files))
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL  RFCS.md marks RFC-002 as Changes requested, but reviews/REVIEW-RFC-002.md does not exist", out)

    def test_reviewed_needs_a_passing_last_round(self):
        files = dict(CLEAN)
        files["reviews/REVIEW-RFC-001.md"] = (
            "# Review\n**Overall verdict**: PASS\n\n## Round 2\n**Overall verdict**: NEEDS WORK\n")
        code, out = run(project(files))
        self.assertEqual(code, 1, out)
        self.assertIn("the last verdict in reviews/REVIEW-RFC-001.md is NEEDS WORK", out)
        files["reviews/REVIEW-RFC-001.md"] += "\n## Round 3\n**Overall verdict**: PASS with follow-ups\n"
        code, out = run(project(files))
        self.assertEqual(code, 0, out)

    def test_an_open_high_conflict_blocks_reviewed(self):
        files = dict(CLEAN)
        files["RFCS.md"] = CLEAN["RFCS.md"] + textwrap.dedent("""
            ## Open conflicts
            - **C1** (High, open): RFC-001 drops writes under concurrent runs, against the PRD's goal.
            - **C2** (Note, open): RFC-002 names a config file nobody confirmed.
            """)
        code, out = run(project(files))
        self.assertEqual(code, 1, out)
        self.assertIn("RFC-001 as Reviewed while High conflict C1", out)
        self.assertNotIn("C2", out)
        files["RFCS.md"] = files["RFCS.md"].replace("(High, open)", "(High, resolved: user accepted in PRD D-4)")
        code, out = run(project(files))
        self.assertEqual(code, 0, out)

    def test_prose_on_rules_lines_and_planned_rfcs_are_not_citations(self):
        files = dict(CLEAN)
        files["RFCs/RFC-002-Redirect.md"] = CLEAN["RFCs/RFC-002-Redirect.md"].replace(
            "**Rules**: SEC-1", "**Rules**: SEC-1 (hash with SHA-256, store UTF-8)")
        files["RFCS.md"] = CLEAN["RFCS.md"] + "\nRFC-003 (rate limits) is planned once RFC-002 ships.\n"
        code, out = run(project(files))
        self.assertEqual(code, 0, out)
        files["RFCs/RFC-002-Redirect.md"] = files["RFCs/RFC-002-Redirect.md"].replace("SEC-1 (", "SEC-9 (")
        code, out = run(project(files))
        self.assertIn("cites rule SEC-9", out)

    def test_scripts_parse_on_the_oldest_supported_python(self):
        import ast
        for name in ("trace-check.py", "check-prompts.py"):
            source = (SCRIPT.parent / name).read_text(encoding="utf-8")
            ast.parse(source, filename=name, feature_version=(3, 8))

    def test_removed_wont_and_implemented_features_need_no_rfc(self):
        files = dict(CLEAN)
        files["FEATURES.md"] = """
            # Features
            | ID | Feature | Priority | Source | Complexity | Acceptance Criteria | Status |
            |----|---------|----------|--------|------------|---------------------|--------|
            | F1 | Create link | Must | FR-1 | Low | returns a code | Planned |
            | F2 | Redirect | Must | FR-2, NFR-1 | Low | p95 < 100 ms | Planned |
            | F3 | QR codes | Won't | -- | Low | -- | -- |
            | F6 | Old idea [REMOVED] | Must | FR-1 | Low | -- | -- |
            | F7 | Admin page | Must | FR-1 | Low | exists | Implemented |
            """
        code, out = run(project(files))
        self.assertEqual(code, 0, out)
        for fid in ("F3", "F6", "F7"):
            self.assertNotIn(fid, out)

    def test_heading_based_priorities_from_older_feature_lists(self):
        code, out = run(project({
            "PRD.md": "# PRD\n",
            "FEATURES.md": """
                ## Must Have
                ### API
                | ID | Feature | Complexity |
                |----|---------|------------|
                | F1 | Create | Low |
                | F2 | Rate limiting | Low |
                ## Could Have
                | ID | Feature | Complexity |
                |----|---------|------------|
                | F3 | Docs | Low |
                """,
            "RULES.md": "- Use TypeScript\n",
            "RFCs/RFC-001-Core.md": "**Features**: F1\n**Builds upon**: None\n",
            "RFCS.md": "RFC-001\n",
        }))
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL  F2 (Must have) is not assigned to any RFC", out)
        self.assertIn("WARN  F3 (Could have) is not assigned to any RFC", out)


def built_project():
    """CLEAN plus numbered criteria, a test plan and a tagged test, all recorded."""
    files = dict(CLEAN)
    files["RFCs/RFC-001-Core.md"] = """
        # RFC-001: Core
        **Features**: F1
        **Depends on**: none
        **Rules**: ARCH-1, SEC-1

        ## Acceptance criteria

        1. A valid URL returns 201 with a code
        2. An invalid URL returns 400
           and stores nothing

        ## Implementation Notes
        Built.
        """
    files["TEST-STRATEGY.md"] = """
        ## RFC-001: Core
        | Criterion | Test | Level |
        |---|---|---|
        | AC 1: creates | post | unit |
        | 2 | bad url | unit |
        """
    files["tests/test_core.py"] = """
        def test_creates():  # RFC-001#1
            pass
        def test_rejects():  # RFC-001#2
            pass
        """
    root = project(files)
    code, out = run(root, "--accept")
    assert code == 0, out
    return root


def committed():
    root = built_project()
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-qm", "built")
    return root


class SpecDriftTest(unittest.TestCase):
    def test_a_recorded_project_is_quiet(self):
        code, out = run(built_project())
        self.assertEqual(code, 0, out)
        self.assertIn("0 failure(s), 0 warning(s)", out)

    def test_a_reworded_requirement_fails_what_was_written_on_it(self):
        root = built_project()
        edit(root, "PRD.md", "Create a short link", "Create a short link that expires")
        code, out = run(root)
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL  FR-1 in PRD.md was reworded after F1 (feature) was", out)
        self.assertIn("built on that: RFC-001 with its test plan and code", out)
        self.assertIn("now: FR-1: Create a short link that expires", out)
        self.assertNotIn("FR-2 was", out)
        # The feature is reread and still right: nothing further down is suspect.
        self.assertEqual(run(root, "--accept", "F1")[0], 0)
        self.assertEqual(run(root)[0], 0, run(root)[1])

    def test_a_change_travels_one_step_at_a_time(self):
        root = built_project()
        edit(root, "PRD.md", "Create a short link", "Create a short link that expires")
        edit(root, "FEATURES.md", "returns a code", "returns a code and an expiry")
        run(root, "--accept", "F1")
        code, out = run(root)
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL  F1 in FEATURES.md was reworded after RFC-001 was", out)

    def test_a_reworded_rule_fails_every_rfc_that_cites_it(self):
        root = built_project()
        edit(root, "RULES.md", "Validate all input", "Validate and log all input")
        out = run(root)[1]
        self.assertIn("SEC-1 in RULES.md was reworded after RFC-001, RFC-002 were", out)

    def test_a_rule_cited_only_in_a_criterion_counts(self):
        files = dict(CLEAN)
        files["RULES.md"] += "- **SEC-2**: Files are private\n"
        files["RFCs/RFC-001-Core.md"] += "\n## Acceptance criteria\n\n1. The file is private (SEC-2)\n"
        root = project(files)
        run(root, "--accept")
        edit(root, "RULES.md", "Files are private", "Files are public")
        self.assertIn("SEC-2 in RULES.md was reworded after RFC-001 was", run(root)[1])

    def test_a_criterion_changed_under_built_code_names_the_tests(self):
        root = built_project()
        edit(root, "RFCs/RFC-001-Core.md", "and stores nothing", "and stores the attempt")
        code, out = run(root)
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL  RFC-001 is marked as built, but criteria 2 changed", out)
        self.assertIn("tests: tests/test_core.py:3", out)
        self.assertIn("WARN  RFC-001's criteria changed after RFC-002", out)
        # Admitting it in the index clears the failure; claiming it is built again brings it back.
        edit(root, "RFCS.md", "Reviewed -- PASS", "Spec changed")
        self.assertNotIn("marked as built", run(root)[1])
        run(root, "--accept")
        edit(root, "RFCS.md", "Spec changed", "Implemented")
        self.assertIn("criteria 2 changed", run(root)[1])
        self.assertEqual(run(root, "--accept", "CODE-001", "RFC-002")[0], 0)
        self.assertIn("FAIL  RFC-001 criteria 2 changed after their rows in TEST-STRATEGY.md", run(root)[1])
        self.assertEqual(run(root, "--accept", "TESTS-001:2")[0], 0)
        self.assertEqual(run(root)[0], 0, run(root)[1])

    def test_unfinished_code_is_a_warning_and_not_silence(self):
        # Agents that trusted a silent check missed a criterion reworded under an RFC still in progress.
        files = {p: (built_project() / p).read_text(encoding="utf-8") for p in ("RFCs/RFC-001-Core.md", "TEST-STRATEGY.md")}
        root = project({**CLEAN, **files, "RFCS.md": CLEAN["RFCS.md"].replace("Reviewed -- PASS", "In progress")})
        run(root, "--accept")
        edit(root, "RFCs/RFC-001-Core.md", "returns 201", "returns 200")
        run(root, "--accept", "TESTS-001")
        code, out = run(root)
        self.assertEqual(code, 0, out)
        self.assertIn("WARN  RFC-001 is unfinished, and criteria 1 changed", out)

    def test_accepting_one_change_leaves_the_other_failing(self):
        root = built_project()
        edit(root, "RULES.md", "Validate all input", "Validate no input")
        edit(root, "RULES.md", "Layered architecture", "Layered design")
        self.assertIn("--accept RFC-001:ARCH-1", run(root)[1])
        run(root, "--accept", "RFC-001:ARCH-1")
        out = run(root)[1]
        self.assertNotIn("ARCH-1 in RULES.md was reworded", out)
        self.assertIn("SEC-1 in RULES.md was reworded after RFC-001, RFC-002 were", out)
        self.assertIn("accepted RFC-001: SEC-1", run(root, "--accept", "RFC-001")[1])

    def test_a_criterion_reworded_before_any_code_fails_its_test_plan_row(self):
        files = {p: (built_project() / p).read_text(encoding="utf-8") for p in ("RFCs/RFC-001-Core.md", "TEST-STRATEGY.md")}
        root = project({**CLEAN, **files, "RFCS.md": CLEAN["RFCS.md"].replace("Reviewed -- PASS", "Not started")})
        run(root, "--accept")
        edit(root, "RFCs/RFC-001-Core.md", "returns 201", "returns 200")
        code, out = run(root)
        self.assertEqual(code, 1, out)
        self.assertIn("then --accept TESTS-001:1", out)
        self.assertIn("now: A valid URL returns 200 with a code", out)

    def test_an_undefined_requirement_fails_wherever_it_is_cited(self):
        for name, old in (("PRD.md", "# PRD\n"), ("RULES.md", "# Rules\n"), ("RFCs/RFC-001-Core.md", "# RFC-001: Core\n")):
            root = built_project()
            edit(root, name, old, old + "Serves FR-99.\n")
            code, out = run(root)
            self.assertEqual(code, 1, out)
            self.assertIn("cites FR-99, which PRD.md does not define", out)

    def test_a_rule_prefix_that_means_something_else_fails(self):
        for prefix in ("CODE", "TESTS", "RFC", "FR"):
            root = built_project()
            edit(root, "RULES.md", "# Rules\n", f"# Rules\n- **{prefix}-1**: No global state\n")
            edit(root, "RFCs/RFC-001-Core.md", "ARCH-1, SEC-1", f"ARCH-1, SEC-1, {prefix}-1")
            code, out = run(root)
            self.assertEqual(code, 1, out)
            self.assertIn(f"rule {prefix}-1 uses {prefix}-, which already means something else", out)
            self.assertNotIn("Traceback", out)

    def test_accept_before_anything_is_cited_writes_nothing(self):
        root = project({"PRD.md": CLEAN["PRD.md"]})
        self.assertIn("nothing to record", run(root, "--accept")[1])
        self.assertFalse((root / "trace-lock.json").exists())

    def test_one_criterion_can_be_accepted_for_the_code(self):
        root = built_project()
        edit(root, "RFCs/RFC-001-Core.md", "returns 201", "returns 200")
        edit(root, "RFCs/RFC-001-Core.md", "returns 400", "returns 422")
        self.assertEqual(run(root, "--accept", "CODE-001:1")[0], 0)
        self.assertIn("criteria 2 changed", run(root)[1])
        self.assertEqual(run(root, "--accept", "CODE-001:9")[0], 2)

    def test_a_dropped_citation_fails_until_confirmed(self):
        root = built_project()
        edit(root, "RFCs/RFC-001-Core.md", "ARCH-1, SEC-1", "ARCH-1")
        code, out = run(root)
        self.assertEqual(code, 1, out)
        self.assertIn("RFC-001 no longer cites SEC-1", out)
        self.assertEqual(run(root, "--accept", "RFC-001:SEC-1")[0], 0)
        self.assertEqual(run(root)[0], 0, run(root)[1])

    def test_a_deleted_criterion_and_a_vanished_rfc_fail(self):
        root = built_project()
        edit(root, "RFCs/RFC-001-Core.md", "1. A valid URL returns 201 with a code\n", "")
        self.assertIn("1: deleted", run(root)[1])
        root = built_project()
        (root / "RFCs/RFC-002-Redirect.md").unlink()
        self.assertIn("RFC-002 is recorded in trace-lock.json but is gone", run(root)[1])

    def test_decisions_and_goals_are_followed_when_cited(self):
        files = dict(CLEAN)
        files["PRD.md"] += "- **D-1**: Codes are random\n- G2: Never lose a link\n"
        files["RULES.md"] += "- **SAFE-1**: Writes are durable (D-1, G2)\n"
        root = project(files)
        run(root, "--accept")
        edit(root, "PRD.md", "Codes are random", "Codes are sequential")
        edit(root, "PRD.md", "Never lose", "Rarely lose")
        out = run(root)[1]
        self.assertIn("D-1 in PRD.md was reworded after SAFE-1 (rule) was", out)
        self.assertIn("G2 in PRD.md was reworded after SAFE-1 (rule) was", out)

    def test_other_ways_to_write_a_requirement(self):
        for label, form in {
            "bracket": "- [{}] {}", "checkbox": "- [ ] **{}**: {}", "paragraph": "**{}**: {}\n", "colon inside": "- **{}:** {}",
            "underscore": "- __{}__: {}", "star list": "* {}: {}", "heading": "### {}: Title\n\n{}\n",
        }.items():
            with self.subTest(label):
                files = dict(CLEAN)
                files["PRD.md"] = "## Product Type\nservice\n\n## Requirements\n" + "\n".join(
                    form.format(i, t) for i, t in (("FR-1", "Create"), ("FR-2", "Redirect"), ("NFR-1", "Fast"), ("NFR-2", "Valid"))) + "\n"
                root = project(files)
                run(root, "--accept")
                self.assertIn("4 requirements", run(root)[1])
                self.assertEqual(run(root)[0], 0, run(root)[1])
                edit(root, "PRD.md", "Create", "Create twice")
                out = run(root)[1]
                self.assertIn("FR-1 in PRD.md was reworded after F1 (feature) was", out)
                self.assertNotIn("FR-2 was", out)

    def test_other_ways_to_write_criteria(self):
        for label, body in {
            "bold number": "**1.** A works\n\n**2.** B", "AC bullets": "- **AC-1**: A works\n- **AC-2**: B", "AC dash": "- AC-1 \u2013 A works\n- AC-2 \u2013 B",
            "checkbox": "- [ ] 1. A works\n- [ ] 2. B", "table": "| # | Criterion |\n|---|---|\n| 1 | A works |\n| 2 | B |",
            "indented": "  1. A works\n  2. B", "second paragraph": "1. A\n\n   It works\n2. B",
            "code block": "1. A prints\n```\n# 2. it works\n```\n2. B", "nested list": "1. A\n   1. it works\n   2. x\n2. B",
        }.items():
            with self.subTest(label):
                files = dict(CLEAN)
                files["RFCs/RFC-001-Core.md"] += "\n## Acceptance Criteria\n\n" + body + "\n\n## Notes\n1. not a criterion\n"
                root = project(files)
                run(root, "--accept")
                self.assertEqual(run(root)[0], 0, run(root)[1])
                edit(root, "RFCs/RFC-001-Core.md", "works", "fails")
                self.assertIn("criteria 1 changed", run(root)[1])

    def test_criteria_it_cannot_follow_are_reported(self):
        files = dict(CLEAN)
        bare = files["RFCs/RFC-001-Core.md"].split("## Acceptance criteria")[0]
        files["RFCs/RFC-001-Core.md"] = bare + "## Acceptance Criteria\n\n        - A valid URL works\n"
        self.assertIn("acceptance criteria of RFC-001 have no numbers", run(project(files))[1])
        files["RFCs/RFC-001-Core.md"] = bare + "## Acceptance Criteria\n\n        ### F1\n        1. A\n        ### F2\n        1. B\n"
        self.assertIn("two criteria are numbered 1", run(project(files))[1])

    def test_a_criterion_added_to_built_code_is_a_change(self):
        root = built_project()
        edit(root, "RFCs/RFC-001-Core.md", "   and stores nothing\n", "   and stores nothing\n3. A duplicate returns 409\n")
        run(root, "--accept")
        out = run(root)[1]
        self.assertIn("criteria 3 changed", out)
        self.assertIn("TEST-STRATEGY.md has no row for RFC-001 criteria 3", out)
        self.assertIn("no test names criteria 3", out)

    def test_formatting_status_and_notes_are_not_changes(self):
        root = built_project()
        edit(root, "PRD.md", "Create a short link", "**Create** a\n  short `link`")
        edit(root, "RFCs/RFC-001-Core.md", "Built.", "Built, then fixed.")
        code, out = run(root)
        self.assertEqual(code, 0, out)
        self.assertIn("0 warning(s)", out)

    def test_a_pipe_inside_a_feature_cell_does_not_hide_the_end_of_the_row(self):
        files = dict(CLEAN)
        files["FEATURES.md"] = files["FEATURES.md"].replace("returns a code |", "`td list | head` works, quietly |")
        root = project(files)
        run(root, "--accept")
        edit(root, "FEATURES.md", "quietly", "loudly")
        self.assertIn("F1 in FEATURES.md was reworded after RFC-001 was", run(root)[1])

    def test_accept_without_ids_never_accepts_a_change(self):
        root = built_project()
        edit(root, "PRD.md", "Create a short link", "Create a short link that expires")
        code, out = run(root, "--accept")
        self.assertIn("not accepted, because what they rely on changed: F1", out)
        self.assertEqual(run(root)[0], 1)

    def test_accept_rejects_an_unknown_id(self):
        root = built_project()
        before = (root / "trace-lock.json").read_text()
        code, out = run(root, "--accept", "F99")
        self.assertEqual(code, 2, out)
        self.assertEqual((root / "trace-lock.json").read_text(), before)

    def test_a_damaged_lock_fails_and_is_not_overwritten(self):
        root = built_project()
        good = (root / "trace-lock.json").read_text(encoding="utf-8")
        for text, message in (("<<<<<<< HEAD\n", "has a merge conflict"), ("{", "is not readable"), (good.replace("Create a short", "Create a long"), "was edited by hand"),
                              (good.replace('"version": 1', '"version": 2'), "written by a newer trace-check.py")):
            (root / "trace-lock.json").write_text(text, encoding="utf-8")
            code, out = run(root)
            self.assertEqual(code, 1, out)
            self.assertIn(message, out)
            self.assertEqual(run(root, "--accept")[0], 2)
            self.assertEqual((root / "trace-lock.json").read_text(encoding="utf-8"), text)

    def test_a_merge_conflict_is_joined_without_accepting_anything(self):
        # Two branches add an RFC each; one of them also rewords FR-1 and accepts that for F1.
        root = built_project()
        edit(root, "RFCs/RFC-001-Core.md", "returns 400", "returns 400 (FR-1)")
        run(root, "--accept")
        git(root, "init", "-q", "-b", "main")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "built")
        rfc = "# RFC-{0}: New\n**Features**: F1\n**Depends on**: none\n**Rules**: SEC-1\n\n## Acceptance criteria\n\n1. Works for {0} (FR-1)\n"
        git(root, "checkout", "-qb", "bob")
        (root / "RFCs/RFC-010-Bob.md").write_text(rfc.format("010"), encoding="utf-8")
        run(root, "--accept")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "bob")
        git(root, "checkout", "-q", "main")
        (root / "RFCs/RFC-009-Ann.md").write_text(rfc.format("009"), encoding="utf-8")
        edit(root, "PRD.md", "Create a short link", "Create a short link that expires")
        run(root, "--accept", "F1:FR-1", "RFC-001:FR-1")
        run(root, "--accept")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "ann")
        with self.assertRaises(subprocess.CalledProcessError):
            git(root, "merge", "bob")
        self.assertIn("FAIL  trace-lock.json has a merge conflict", run(root)[1])
        code, out = run(root, "--accept")
        self.assertEqual(code, 0, out)
        out = run(root)[1]
        self.assertIn("FAIL  FR-1 in PRD.md was reworded after RFC-010 was written against it", out)

    def test_the_reviewer_sees_what_a_doctored_lock_hides(self):
        root = committed()
        edit(root, "PRD.md", "Create a short link", "Create a short link that expires")
        run(root, "--accept", "F1")
        lock = root / "trace-lock.json"
        honest = lock.read_text(encoding="utf-8")
        self.assertIn("was: FR-1: Create a short link\n", run(root, "--since", "HEAD")[1])
        without = json.loads(honest)
        without["wording"] = {}
        swapped = json.loads(honest)
        swapped["wording"] = {m: t.replace("link that expires", "link") for m, t in swapped["wording"].items()}
        lock.write_text(json.dumps(without), encoding="utf-8")
        out = run(root, "--since", "HEAD")[1]
        self.assertIn("was: FR-1: Create a short link\n", out)
        self.assertIn("now: FR-1: Create a short link that expires\n", out)
        lock.write_text(json.dumps(swapped), encoding="utf-8")
        code, out = run(root, "--since", "HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL  trace-lock.json is not readable, was edited by hand", out)

    def test_setting_a_built_rfc_back_is_shown_to_the_reviewer(self):
        root = committed()
        edit(root, "RFCs/RFC-001-Core.md", "returns 201", "returns 200")
        edit(root, "RFCS.md", "Reviewed -- PASS", "In progress")
        self.assertIn("NOTE  RFC-001 was built and is not any more: its code still does what criteria 1 said before", run(root, "--since", "HEAD")[1])

    def test_since_an_unknown_commit_or_with_links_removed_fails(self):
        root = committed()
        self.assertIn("FAIL  --since nowhere: git does not know that commit", run(root, "--since", "nowhere")[1])
        lock = json.loads((root / "trace-lock.json").read_text(encoding="utf-8"))
        del lock["links"]["F1"]
        (root / "trace-lock.json").write_text(json.dumps(lock), encoding="utf-8")
        self.assertIn("FAIL  trace-lock.json no longer records F1:FR-1", run(root, "--since", "HEAD")[1])

    def test_a_tag_or_a_document_that_points_at_nothing_fails(self):
        root = built_project()
        tests = root / "tests/test_core.py"
        tests.write_text("def test_x():  # RFC-001#9\n    pass\n", encoding="utf-8")
        self.assertIn("FAIL  tests/test_core.py:1 names RFC-001#9, but RFC-001 has no criterion 9", run(root)[1])
        tests.write_text("def test_x():  # RFC-1#2, RFC-7#1\n    pass\n", encoding="utf-8")
        out = run(root)[1]
        self.assertNotIn("RFC-1#2", out)
        self.assertIn("there is no RFC-7", out)
        edit(root, "RULES.md", "- **SEC-1**: Validate all input (NFR-2)", "")
        self.assertIn("FAIL  SEC-1 is recorded in trace-lock.json but is gone", run(root)[1])

    def test_a_second_definition_cannot_stand_in_for_the_first(self):
        root = project({**CLEAN, "PRD.md": CLEAN["PRD.md"].replace("- **FR-1**: Create", "**FR-1**: Create")})
        run(root, "--accept")
        edit(root, "PRD.md", "**FR-1**: Create a short link", "**FR-1**: Create any link")
        edit(root, "PRD.md", "## Product Type", "## Summary\n\n**FR-1**: Create a short link\n\n## Product Type")
        self.assertIn("FAIL  FR-1 in PRD.md was reworded", run(root)[1])

    def test_work_merged_unrecorded_cannot_be_reworded_in_silence(self):
        root = built_project()
        edit(root, "PRD.md", "- **NFR-2**", "- **FR-3**: Expire links after 30 days\n- **NFR-2**")
        edit(root, "FEATURES.md", "| F3 | QR codes | Won't | -- |", "| F3 | Expiry | Won't | FR-3 |")
        git(root, "init", "-q", "-b", "main")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "unrecorded")
        self.assertEqual(run(root)[0], 0)
        code, out = run(root, "--since", "main")
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL  not recorded in trace-lock.json yet: F3", out)
        edit(root, "PRD.md", "after 30 days", "after 3 days")
        run(root, "--accept")
        out = run(root, "--since", "main")[1]
        self.assertIn("NOTE  FR-3, accepted for F3", out)
        self.assertIn("was: FR-3: Expire links after 30 days", out)

    def test_two_edits_in_one_requirement_are_both_shown(self):
        root = built_project()
        filler = " ".join(f"Clause {n} stays." for n in range(60))
        edit(root, "PRD.md", "Create a short link", f"Export as CSV. {filler} Only the owner may")
        run(root, "--accept", "F1")
        git(root, "init", "-q", "-b", "main")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "base")
        edit(root, "PRD.md", "as CSV", "as a CSV")
        edit(root, "PRD.md", "Only the owner may", "Anyone may")
        self.assertIn("Anyone may", run(root)[1])
        run(root, "--accept", "F1")
        out = run(root, "--since", "main")[1]
        self.assertIn("as a CSV", out)
        self.assertIn("Anyone may", out)

    def test_progress_and_empty_columns_are_not_changes_and_stars_are(self):
        root = built_project()
        text = (root / "FEATURES.md").read_text(encoding="utf-8")
        rows = [line + (" Owner | Notes |" if "ID" in line else "---|---|" if "--|" in line else " ann | |") if line.startswith("|") else line for line in text.splitlines()]
        (root / "FEATURES.md").write_text("\n".join(rows) + "\n", encoding="utf-8")
        self.assertEqual(run(root)[0], 0, run(root)[1])
        edit(root, "PRD.md", "Create a short link", "Create a `*.csv` link")
        run(root, "--accept", "F1")
        edit(root, "PRD.md", "`*.csv`", "`.csv`")
        self.assertIn("now: FR-1: Create a .csv link", run(root)[1])

    def test_the_restore_command_works_as_printed(self):
        top = Path(tempfile.mkdtemp(dir=TEMP.name))
        shutil.copytree(built_project(), top / "docs")
        git(top, "init", "-q", "-b", "main")
        git(top, "add", "-A")
        git(top, "commit", "-qm", "base")
        (top / "docs/trace-lock.json").unlink()
        done = subprocess.run([sys.executable, str(SCRIPT), "docs", "--since", "main"], cwd=top, capture_output=True, text=True)
        command = re.search(r"restore it \((git .*?)\)", done.stdout).group(1)
        subprocess.run(command.split(), cwd=top, check=True, capture_output=True)
        self.assertTrue((top / "docs/trace-lock.json").exists())

    def test_accepting_what_is_gone_or_never_was(self):
        root = built_project()
        self.assertEqual(run(root, "--accept", "typo=>x")[0], 2)
        for name in ("RFCs/RFC-001-Core.md", "TEST-STRATEGY.md"):
            (root / name).unlink()
        run(root, "--accept", "RFC-001")
        self.assertNotRegex((root / "trace-lock.json").read_text(encoding="utf-8"), '"(CODE|TESTS)-001"')

    def test_a_month_of_ordinary_edits_is_quiet(self):
        """None of these changes what a requirement asks for."""
        prd = ("# P\n\n## Overview\n\n| ID | Title | Priority | State |\n|---|---|---|---|\n| FR-1 | Export | Must | open |\n\n"
               "### FR-1: Export invoices\n\nAs CSV.\n\n## Quality\n\n- **NFR-1**: Audit log kept 7 years\n\nReviewed by Sam.\n")
        root = project({**CLEAN, "PRD.md": prd, "FEATURES.md": CLEAN["FEATURES.md"].replace("FR-2, NFR-1", "NFR-1"),
                        "RULES.md": "- **SEC-1**: Validate (NFR-1)\n- **ARCH-1**: Layers\n"})
        run(root, "--accept")
        git(root, "init", "-q", "-b", "main")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "base")
        self.assertEqual(run(root, "--since", "main")[0], 0, run(root)[1])
        edits = [
            ("PRD.md", "## Overview", "## Contents\n\n- [FR-1: Export invoices](#fr-1-export-invoices)\n\n## Overview"),
            ("PRD.md", "Reviewed by Sam.", "Reviewed by Ann."),
            ("PRD.md", "| open |", "| shipped |"),
            ("PRD.md", "Reviewed by Sam.", "## Plan\n\n- FR-1 and NFR-1 ship in v1.0\n\n**FR-1**: legal wants this by March.\n"),
            ("PRD.md", "## Quality", "<!-- was:\n- **NFR-1**: Audit log kept 5 years\n-->\n\n## Quality"),
            ("RFCS.md", "| RFC-002 | Redirect | RFC-001 | Not started |", "| RFC-002 | Redirect | RFC-001 | In progress |"),
            ("RFCS.md", "| RFC-002 | Redirect | RFC-001 | Not started |", "| RFC-002 | Redirect | RFC-001 | Not started |\n\n## Risks\n\n| Risk | Status |\n|---|---|\n| RFC-002 may slip | Open |"),
        ]
        for name, old, new in edits:
            with self.subTest(new):
                edit(root, name, old, new)
                code, out = run(root, "--since", "main")
                self.assertEqual(code, 0, out)
                git(root, "checkout", "-q", ".")
        (root / "RFCs/RFC-TEMPLATE.md").write_text("# RFC-000\n", encoding="utf-8")
        (root / "RFCs/RFC-000-template.md").write_text("# RFC-000\n", encoding="utf-8")
        text = (root / "FEATURES.md").read_text(encoding="utf-8").splitlines()
        (root / "FEATURES.md").write_text("\n".join(l + (" Sprint |" if "ID" in l else "---|" if "--|" in l else " S12 |") if l.startswith("|") else l for l in text), encoding="utf-8")
        self.assertEqual(run(root, "--since", "main")[0], 0, run(root)[1])

    def test_criteria_without_numbers_are_followed_as_one_block(self):
        root = project({"PRD.md": "# P\n- **FR-1**: x\n", "RFCS.md": "| RFC | Status |\n|---|---|\n| RFC-1 | Implemented |\n",
                        "RFCs/RFC-1-a.md": "# RFC-1\n**Requirements**: none\n\n## Acceptance criteria\n\n- [ ] One row\n- [x] A header\n"})
        run(root, "--accept")
        self.assertEqual(run(root)[0], 0, run(root)[1])
        edit(root, "RFCs/RFC-1-a.md", "One row", "Two rows")
        self.assertIn("FAIL  RFC-1 is marked as built, but criteria all changed", run(root)[1])
        run(root, "--accept", "CODE-1:all")
        self.assertEqual(run(root)[0], 0, run(root)[1])

    HAND = {"PRD.md": "# P\n\n1. **FR-1**: An invoice can be exported as CSV.\n2. **FR-2**: An invoice can be printed.\n",
            "RFCS.md": "| RFC | Status |\n|---|---|\n| RFC-001 | Implemented |\n",
            "RFCs/RFC-001-a.md": "# RFC-001\n**Requirements**: FR-1,\nFR-2\n\n## Acceptance criteria\n\nAll of these hold:\n\n1. One row per item\n2. Totals are right\n\n"
                                 "The file must be UTF-8 with a BOM.\n\n- Empty invoices give a header only\n\n### Edge cases\n\n- Negative amounts get a minus sign\n\n"
                                 "```\nid,total\n```\n\n| Case | Result |\n|---|---|\n| No tax | blank |\n\n## Import\n\n### Acceptance criteria\n\n3. It rejects bad rows\n"}

    def hand_written(self, **changes):
        root = project({**self.HAND, **{k.replace("_", "/").replace("RFC/001", "RFC-001"): v for k, v in changes.items()}})
        run(root, "--accept")
        code, out = run(root)
        self.assertEqual(code, 0, out)
        return root

    def test_nothing_in_a_criteria_section_changes_unseen(self):
        """Text between, below or outside the numbers, and a second section."""
        for old, new, key in [("with a BOM", "without a BOM", "rest"), ("header only", "empty file", "rest"), ("a minus sign", "parentheses", "rest"),
                              ("id,total", "id;total", "rest"), ("| blank |", "| zero |", "rest"), ("rejects bad", "accepts bad", "3"), ("One row", "Two rows", "1")]:
            with self.subTest(new):
                root = self.hand_written()
                edit(root, "RFCs/RFC-001-a.md", old, new)
                code, out = run(root)
                self.assertEqual(code, 1, out)
                self.assertIn(f"--accept CODE-001:{key}", out)
                run(root, "--accept", f"CODE-001:{key}")
                self.assertEqual(run(root)[0], 0, run(root)[1])

    def test_citations_on_wrapped_lines_in_lists_and_in_prose(self):
        for line in ("**Requirements**: FR-1,\nFR-2", "**Requirements**: FR-1\n  and see\n**Implements**: x\n\nImplements FR-2.",
                     "**Requirements**:\n- FR-1\n- FR-2", "**Requirements**:\n\n* [FR-1](x)\n* [FR-2](y)", "Implements FR-1 and FR-2."):
            with self.subTest(line):
                root = project({**self.HAND, "RFCs/RFC-001-a.md": self.HAND["RFCs/RFC-001-a.md"].replace("**Requirements**: FR-1,\nFR-2", line)})
                run(root, "--accept")
                self.assertEqual(run(root)[0], 0, run(root)[1])
                edit(root, "PRD.md", "be printed", "be faxed")
                self.assertIn("FAIL  FR-2 in PRD.md was reworded", run(root)[1])

    def test_citations_wrapped_in_the_middle_or_shortened(self):
        for line in ("**Requirements**:\n- FR-1: export, which is\n  the main thing\n- FR-2: printing", "Implements FR-1 and\nFR-2 from the PRD.",
                     "**Requirements**: FR-1 for the export and\nalso FR-2", "**Requirements**: FR-1, 2 and 3", "**Requirements**: FR-1/2", "**Requirements**: FR-1 & 2", "This RFC implements FR-1 and FR-2."):
            with self.subTest(line):
                root = project({**self.HAND, "RFCs/RFC-001-a.md": self.HAND["RFCs/RFC-001-a.md"].replace("**Requirements**: FR-1,\nFR-2", line)})
                run(root, "--accept")
                edit(root, "PRD.md", "be printed", "be faxed")
                self.assertIn("FAIL  FR-2 in PRD.md was reworded", run(root)[1])

    def test_a_table_that_belongs_to_a_criterion(self):
        """Its Status column is an answer, not progress, and its numbers are no criteria."""
        for head, row, new in (("Request | Status", "GET /missing | 404", "GET /missing | 410"), ("In | Out", "1.005 | 1.01", "1.005 | 1.00"), ("Locale | Date", "de | 1.2.2026", "de | 2026-02-01")):
            for indent, key in (("   ", "2"), ("", "rest")):
                with self.subTest(head=head, key=key):
                    rfc = f"# R\n**Requirements**: FR-1\n\n## Acceptance criteria\n\n1. One row\n2. Follows the table:\n\n{indent}| {head} |\n{indent}|---|---|\n{indent}| {row} |\n"
                    root = project({**self.HAND, "RFCs/RFC-001-a.md": rfc, "tests/a.py": "# RFC-001#1 RFC-001#2\n"})
                    run(root, "--accept")
                    self.assertIn("0 failure(s), 0 warning(s)", run(root)[1])
                    edit(root, "RFCs/RFC-001-a.md", row, new)
                    out = run(root)[1]
                    self.assertIn(f"--accept CODE-001:{key}", out)
                    self.assertIn("1 failure(s)", out)

    def test_a_status_that_only_starts_like_an_unbuilt_one(self):
        for status in ("Ready for review", "Open for review"):
            root = project({**self.HAND, "RFCS.md": self.HAND["RFCS.md"].replace("Implemented", status)})
            run(root, "--accept")
            edit(root, "RFCs/RFC-001-a.md", "One row", "Two rows")
            self.assertEqual(run(root)[0], 1, status)

    def test_a_lock_from_a_script_that_read_differently(self):
        root = self.hand_written()
        edit(root, "trace-lock.json", '"reader": 1', '"reader": 0')
        self.assertNotIn("another version", run(root)[1])  # nothing differs
        edit(root, "PRD.md", "be printed", "be faxed")
        self.assertIn("recorded by another version of this script", run(root)[1])
        run(root, "--accept")
        self.assertIn("another version", run(root)[1])  # something is still open
        run(root, "--accept", "RFC-001:FR-2")
        self.assertIn("0 failure(s), 0 warning(s)", run(root)[1])

    def test_requirements_named_as_out_of_scope(self):
        rfc = self.HAND["RFCs/RFC-001-a.md"]
        for line in ("**Out of scope**: FR-2", "**Requirements**: none\nPure refactoring, FR-2 is not touched."):
            root = project({**self.HAND, "RFCs/RFC-001-a.md": rfc.replace("**Requirements**: FR-1,\nFR-2", ("" if "none" in line else "**Requirements**: FR-1\n") + line)})
            run(root, "--accept")
            self.assertIn("0 failure(s), 0 warning(s)", run(root)[1])
            edit(root, "PRD.md", "be printed", "be faxed")
            self.assertEqual(run(root)[0], 0)

    def test_a_list_of_files_beside_the_requirements(self):
        """What /document-existing writes."""
        root = project({**self.HAND, "PRD.md": self.HAND["PRD.md"] + "\n## Sources\n\n| ID | Files |\n|---|---|\n| FR-1 | src/a.ts |\n"})
        run(root, "--accept")
        edit(root, "PRD.md", "src/a.ts", "src/b.ts")
        self.assertIn("0 failure(s), 0 warning(s)", run(root)[1])

    def test_the_lock_of_the_example_is_still_read_the_same_way(self):
        """If this fails after a change to the parser, every lock out there fails too: raise READER, and record the example again."""
        self.assertIn("0 failure(s), 0 warning(s)", run(SCRIPT.parent.parent / "examples/cronnext")[1])

    def test_a_table_right_below_a_requirement_or_a_list(self):
        prd = "# P\n\n- **FR-1**: Errors use these codes:\n\n| Case | Code |\n|---|---|\n| missing | 404 |\n\n- **FR-2**: An invoice can be printed.\n"
        rfc = "# R\n**Requirements**: FR-1\n\n## Acceptance criteria\n\n- Each request answers as below.\n\n| # | Request | Status |\n|---|---|---|\n| 1 | GET /missing | 404 |\n"
        for name in ("PRD.md", "RFCs/RFC-001-a.md"):
            root = project({**self.HAND, "PRD.md": prd, "RFCs/RFC-001-a.md": rfc})
            run(root, "--accept")
            self.assertEqual(run(root)[0], 0, run(root)[1])
            edit(root, name, "|---|---|", "| ----- | :---: |")
            self.assertEqual(run(root)[0], 0, run(root)[1])
            edit(root, name, "404", "410")
            self.assertEqual(run(root)[0], 1, name)

    def test_steps_below_a_bullet_are_no_criteria(self):
        rfc = "# R\n**Requirements**: FR-1\n\n## Acceptance criteria\n\n- Import works:\n  1. upload\n  2. see the rows\n- Export works:\n  1. click\n  2. save\n"
        root = project({**self.HAND, "RFCs/RFC-001-a.md": rfc})
        run(root, "--accept")
        self.assertEqual(run(root)[0], 0, run(root)[1])
        edit(root, "RFCs/RFC-001-a.md", "- Export", "\n- Export")
        self.assertEqual(run(root)[0], 0, run(root)[1])

    def test_a_label_nobody_reads_is_named(self):
        rfc = self.HAND["RFCs/RFC-001-a.md"].replace("**Requirements**: FR-1,\nFR-2", "**PRD refs**: FR-1, FR-2").replace("One row per item", "One row per item (FR-1)")
        out = run(project({**self.HAND, "RFCs/RFC-001-a.md": rfc}))[1]
        self.assertIn("RFC-001-a.md: names FR-2 above its first section", out)
        self.assertNotIn("above its first section", run(self.hand_written())[1])

    def test_a_heading_between_criteria_counts(self):
        root = self.hand_written()
        edit(root, "RFCs/RFC-001-a.md", "### Edge cases", "### Edge cases, admins only")
        self.assertIn("--accept CODE-001:rest", run(root)[1])

    def test_a_requirement_and_its_parts(self):
        """FR-2.1 rests on what FR-2 says, and not on FR-2.2."""
        lists = "- **FR-2**: Every file is checked before loading.\n  - **FR-2.1**: Size at most 10 MB.\n  - **FR-2.2**: Type is CSV.\n"
        heads = "### FR-2: Checks\n\nEvery file is checked before loading.\n\n#### FR-2.1: Size\n\nSize at most 10 MB.\n\n#### FR-2.2: Type\n\nType is CSV.\n"
        for prd in (lists, heads):
            for cited, old, new, node in (("FR-2.1", "before", "after", "FR-2"), ("FR-2.1", "10 MB", "50 MB", "FR-2.1"), ("FR-2.1", "is CSV", "is XLSX", None), ("FR-2", "is CSV", "is XLSX", "FR-2.2")):
                with self.subTest(prd=prd[:9], cited=cited, new=new):
                    root = project({**self.HAND, "PRD.md": prd, "RFCs/RFC-001-a.md": self.HAND["RFCs/RFC-001-a.md"].replace("FR-1,\nFR-2", cited)})
                    run(root, "--accept")
                    self.assertEqual(run(root)[0], 0, run(root)[1])
                    edit(root, "PRD.md", old, new)
                    code, out = run(root)
                    self.assertEqual(code, 1 if node else 0, out)
                    if node:
                        self.assertIn(f"FAIL  {node} in PRD.md was reworded", out)
                        self.assertIn("1 failure(s)", out)

    def test_columns_that_track_work_and_columns_that_do_not(self):
        prd = ("# P\n\n| ID | Requirement | Notes | Release |\n|---|---|---|---|\n| FR-1 | Export | At least 12 rows | 1.0 |\n| FR-2 | Print | - | 1.0 |\n\n"
               "## Trace\n\n| ID | RFC | Tested |\n|---|---|---|\n| FR-1 | RFC-001 | no |\n")
        rfc = "# R\n**Requirements**: FR-1, FR-2\n\n## Acceptance criteria\n\n| # | Criterion | Status |\n|---|---|---|\n| 1 | One row | open |\n| 2 | Totals | open |\n"
        for name, old, new, code in (("PRD.md", "12 rows", "8 rows", 1), ("PRD.md", "12 rows | 1.0", "12 rows | 2.0", 0), ("PRD.md", "| no |", "| yes |", 0),
                                     ("RFCs/RFC-001-a.md", "One row | open", "One row | done", 0), ("RFCs/RFC-001-a.md", "One row", "Two rows", 1)):
            with self.subTest(new):
                root = project({**self.HAND, "PRD.md": prd, "RFCs/RFC-001-a.md": rfc})
                run(root, "--accept")
                self.assertEqual(run(root)[0], 0, run(root)[1])
                edit(root, name, old, new)
                self.assertEqual(run(root)[0], code, run(root)[1])

    def test_what_a_hand_written_index_may_say(self):
        """A planned or withdrawn RFC without a file, one RFC with predecessors and one without, a place called US-EAST-1."""
        root = project({**self.HAND, "PRD.md": self.HAND["PRD.md"] + "\nHosted in US-EAST-1.\n",
                        "RFCS.md": self.HAND["RFCS.md"].replace("Implemented", "Changes requested") + "| RFC-002 | Not started |\n| RFC-003 | Withdrawn |\n| RFC-004 | Not started |\n",
                        "RFCs/RFC-002-b.md": "# RFC-002\n**Requirements**: FR-2\n**Depends on**: RFC-001\n\n## Acceptance criteria\n\n1. x\n"})
        run(root, "--accept")
        code, out = run(root)
        self.assertEqual(code, 0, out)
        self.assertIn("WARN  RFCS.md lists RFC-004, which has no file", out)
        self.assertNotIn("RFC-003", out)

    def test_a_roadmap_in_the_index_does_not_switch_the_check_off(self):
        index = self.HAND["RFCS.md"]
        roadmap = "| Phase | RFC | Status |\n|---|---|---|\n| 2 | RFC-001 follow-up | Planned |\n\n"
        both = roadmap.replace(" follow-up", "")
        for text, said in ((roadmap + index, False), (index + "\n" + roadmap, False), (both + index, True), (index + "\n" + both, True)):
            root = project({**self.HAND, "RFCS.md": text})
            run(root, "--accept")
            self.assertEqual("gives RFC-001 two statuses, 'Implemented' and 'Planned'" in run(root)[1], said)
            edit(root, "RFCs/RFC-001-a.md", "One row", "Two rows")
            self.assertEqual(run(root)[0], 1)

    def test_a_question_about_a_requirement_does_not_replace_it(self):
        root = self.hand_written()
        with (root / "PRD.md").open("a", encoding="utf-8") as f:
            f.write("\n## Open questions\n\n### FR-1: which delimiter?\n\nComma, probably.\n")
        self.assertEqual(run(root)[0], 1)
        run(root, "--accept", "RFC-001:FR-1")
        edit(root, "PRD.md", "as CSV", "as XLSX")
        self.assertIn("FAIL  FR-1 in PRD.md was reworded", run(root)[1])

    def test_an_item_put_in_above_changes_no_requirement(self):
        root = self.hand_written()
        edit(root, "PRD.md", "1. **FR-1**", "1. **FR-3**: An invoice has a number.\n2. **FR-1**")
        edit(root, "PRD.md", "2. **FR-2**", "3. **FR-2**")
        self.assertEqual(run(root)[0], 0, run(root)[1])

    def test_ids_with_an_area_a_sub_number_or_a_letter(self):
        for one, two in (("REQ-AUTH-001", "REQ-AUTH-002"), ("FR-2.1", "FR-2.2"), ("FR-1", "FR-1.1"), ("NFR-12a", "NFR-12b")):
            with self.subTest(one):
                root = project({k: v.replace("FR-1", "@1").replace("FR-2", "@2").replace("@1", one).replace("@2", two) for k, v in self.HAND.items()})
                run(root, "--accept")
                code, out = run(root)
                self.assertEqual(code, 0, out)
                self.assertIn("2 requirements", out)
                edit(root, "PRD.md", "be printed", "be faxed")
                out = run(root)[1]
                self.assertIn(f"FAIL  {two} in PRD.md was reworded", out)
                self.assertNotIn(f"FAIL  {one} in", out)
                self.assertEqual(run(root, "--accept", f"RFC-001:{two}")[0], 0)
                self.assertEqual(run(root)[0], 0, run(root)[1])
        module = {}
        exec(compile(SCRIPT.read_text(encoding="utf-8").split("def main()")[0], "x", "exec"), module)
        self.assertEqual(module["cited_ids"](module["REQUIREMENT"], "FR-2.1 to FR-2.3, REQ-AUTH-001\u2013003. FR-7."),
                         ["FR-2.1", "FR-2.2", "FR-2.3", "REQ-AUTH-001", "REQ-AUTH-002", "REQ-AUTH-003", "FR-7"])

    def test_a_status_without_latin_letters_or_a_review_folder(self):
        for status, words in (("\u2705", "which nothing here knows"), ("\u5b8c\u4e86", "which nothing here knows"), ("Reviewed", "0 warning(s)"), ("Shipped", "0 warning(s)")):
            root = project({**self.HAND, "RFCS.md": self.HAND["RFCS.md"].replace("Implemented", status)})
            run(root, "--accept")
            code, out = run(root)
            self.assertEqual(code, 0, out)
            self.assertIn(words, out)
            edit(root, "RFCs/RFC-001-a.md", "One row", "Two rows")
            self.assertEqual(run(root)[0], 1, status)

    def test_a_conflict_nobody_can_read_is_said(self):
        root = built_project()
        with (root / "RFCS.md").open("a", encoding="utf-8") as f:
            f.write("\n## Open conflicts\n\n1. RFC-001 and FR-1 disagree about the code.\n2. **C2** (Note, open): RFC-002 is vague\n")
        self.assertIn("1 of the entries under Open conflicts", run(root)[1])

    def test_the_version_is_the_released_one(self):
        self.assertEqual(run(SCRIPT.parent, "--version"), (0, "trace-check " + re.search(r'^VERSION="(.*)"', (SCRIPT.parent.parent / "install.sh").read_text(), re.M).group(1) + "\n"))

    def test_ranges_and_numbers_in_other_shapes(self):
        rfc = "# RFC-1\n**Requirements**: FR-1\u20133\n\n## Acceptance criteria\n\n1.1 One\n"
        root = project({"PRD.md": "# P\n- **FR-1**: a\n- **FR-2**: b\n- **FR-3**: c\n", "RFCs/RFC-1-a.md": rfc.replace("1.1 One", "1.1. One\n1.2. Two\n1.3. Three"),
                        "RFCS.md": "| RFC | Status |\n|---|---|\n| RFC-1 | Implemented |\n",
                        "TEST-STRATEGY.md": "## RFC-1: a\n| Criterion | Test |\n|---|---|\n| 1.1-1.3 | all |\n", "tests/test_a.py": "# RFC-1#1.1 RFC-001#1.2\n"})
        code, out = run(root)
        self.assertEqual(code, 0, out)
        self.assertNotIn("there is no RFC", out)
        self.assertIn("RFC-1", run(root, "--impact", "FR-2")[1])
        code, out = run(root, "--accept", "FR-2")
        self.assertEqual(code, 2)
        self.assertIn("--accept RFC-1:FR-2", out)

    def test_since_on_a_branch_that_is_behind(self):
        root = committed()
        git(root, "checkout", "-qb", "stale")
        git(root, "checkout", "-q", "main")
        edit(root, "PRD.md", "Create a short link", "Create a short link that expires")
        run(root, "--accept", "F1")
        git(root, "commit", "-qam", "ahead")
        git(root, "checkout", "-q", "stale")
        code, out = run(root, "--since", "main")
        self.assertEqual(code, 0, out)
        self.assertNotIn("NOTE", out)

    def test_a_dropped_citation_is_shown_to_the_reviewer(self):
        root = committed()
        edit(root, "RFCs/RFC-001-Core.md", "ARCH-1, SEC-1", "ARCH-1")
        run(root, "--accept", "RFC-001:SEC-1")
        self.assertIn("NOTE  SEC-1 is no longer cited by, or gone together with, RFC-001", run(root, "--since", "HEAD")[1])

    def test_since_without_git_or_a_prd_fails(self):
        code, out = run(built_project(), "--since", "main")
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL  --since main needs git", out)
        self.assertEqual(run(project({"notes.md": "x"}), "--since", "main")[0], 2)

    def test_one_word_replaced_everywhere_is_one_failure_and_one_accept(self):
        many = "".join(f"- **FR-{n}**: The system shall do {n}\n" for n in range(1, 31))
        rows = "".join(f"| F{n} | Does {n} | Must | FR-{n} | Low | works |\n" for n in range(1, 31))
        root = project({"PRD.md": "# PRD\n" + many + "- **FR-31**: The system stops\n",
                        "FEATURES.md": "| ID | Feature | Priority | Source | Complexity | Acceptance Criteria |\n|---|---|---|---|---|---|\n" + rows + "| F31 | Stop | Must | FR-31 | Low | stops |\n"})
        run(root, "--accept")
        text = (root / "PRD.md").read_text(encoding="utf-8")
        (root / "PRD.md").write_text(text.replace("system shall", "service shall").replace("system stops", "service never stops"), encoding="utf-8")
        code, out = run(root)
        self.assertEqual(code, 1, out)
        self.assertIn("2 failure(s)", out)
        self.assertIn("'system' became 'service' in 30 places", out)
        self.assertIn("in 30 link(s)", run(root, "--accept", "system=>service")[1])
        out = run(root)[1]
        self.assertIn("1 failure(s)", out)
        self.assertIn("FR-31 in PRD.md was reworded", out)

    def test_a_requirement_in_a_table_and_in_a_list(self):
        prd = "# PRD\n| ID | Requirement |\n|---|---|\n| FR-1 | Locks for 15 minutes |\n| FR-2 | Redirect |\n\n- **NFR-1**: Fast\n- **NFR-2**: Safe\n\n## Open questions\n- FR-1: should it be configurable?\n"
        root = project({**CLEAN, "PRD.md": prd})
        run(root, "--accept")
        edit(root, "PRD.md", "15 minutes", "15 seconds")
        self.assertIn("FAIL  FR-1 in PRD.md was reworded", run(root)[1])

    def test_started_as_a_command(self):
        root = built_project()
        done = subprocess.run([sys.executable, str(SCRIPT), str(root)], capture_output=True)
        self.assertEqual((done.returncode, done.stderr), (0, b""), done.stdout)
        edit(root, "PRD.md", "Create a short link", "Create a long link")
        self.assertEqual(subprocess.run([sys.executable, str(SCRIPT), str(root)], capture_output=True).returncode, 1)

    def test_a_console_that_is_not_utf8(self):
        root = built_project()
        edit(root, "PRD.md", "Create a short link", "Create a \u2192 link")
        result = subprocess.run([sys.executable, str(SCRIPT), str(root)], capture_output=True, env={**os.environ, "PYTHONIOENCODING": "cp1252"})
        self.assertNotIn(b"Traceback", result.stderr)
        self.assertIn("Create a \u2192 link", result.stdout.decode("utf-8"))
        (root / "PRD.md").write_text("# PRD\n- **FR-1**: x\n", encoding="utf-16")
        self.assertIn("FAIL  PRD.md is not UTF-8", run(root)[1])

    def test_since_catches_a_removed_or_trimmed_lock_and_shows_what_was_accepted(self):
        root = built_project()
        git(root, "init", "-q")
        git(root, "add", "-A")
        git(root, "commit", "-qm", "built")
        self.assertEqual(run(root, "--since", "HEAD")[0], 0)
        edit(root, "PRD.md", "Create a short link", "Create a short link that expires")
        lock = root / "trace-lock.json"
        recorded = lock.read_text(encoding="utf-8")
        lock.unlink()
        self.assertEqual(run(root)[0], 0)  # without --since nothing remembers there was one
        code, out = run(root, "--since", "HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("trace-lock.json was removed", out)
        lock.write_text(recorded.replace('"F1": {', '"F1x": {'), encoding="utf-8")
        code, out = run(root, "--since", "HEAD")
        self.assertEqual(code, 1, out)
        self.assertIn("no longer records F1:FR-1", out)
        # Recording it afresh passes, as accepting does, but the reviewer is shown what that waved through.
        lock.unlink()
        run(root, "--accept")
        code, out = run(root, "--since", "HEAD")
        self.assertEqual(code, 0, out)
        self.assertIn("NOTE  FR-1, accepted for F1", out)
        self.assertIn("now: FR-1: Create a short link that expires", out)
        self.assertIn("git does not know that commit", run(root, "--since", "nowhere")[1])

    def test_formatters_do_not_set_it_off(self):
        root = built_project()
        for old, new in (("- **FR-1**", "* **FR-1**"), ("- **FR-2**", "- [x] __FR-2__")):
            edit(root, "PRD.md", old, new)
        edit(root, "RULES.md", "Validate all input", "Validate _all_ input")
        edit(root, "RFCs/RFC-001-Core.md", "1. A valid", "1) A valid")
        code, out = run(root)
        self.assertEqual(code, 0, out)
        self.assertIn("0 failure(s), 0 warning(s)", out)

    def test_composed_and_decomposed_letters_are_the_same_text(self):
        files = {**CLEAN, "PRD.md": CLEAN["PRD.md"].replace("Create a short link", "K\u0131sa ba\u011flant\u0131")}
        root = project(files)
        run(root, "--accept")
        edit(root, "PRD.md", "ba\u011flant\u0131", "bag\u0306lant\u0131")
        self.assertIn("0 failure(s)", run(root)[1])

    def test_case_numbers_and_negation_are_changes(self):
        for old, new in (("below 100 ms", "below 900 ms"), ("Validate all input\n", "validate ALL input\n")):
            root = built_project()
            edit(root, "PRD.md", old, new)
            self.assertEqual(run(root)[0], 1, new)

    def test_requirements_written_as_a_title_with_text_below(self):
        for style in ("**FR-1: Create**\n\nMakes a link.\n\nIt never expires.\n", "- **FR-1**: Create\n\nMakes a link.\n\nIt never expires.\n",
                      "| ID | Title |\n|---|---|\n| FR-1 | Create |\n\n**FR-1**: Makes a link. It never expires.\n"):
            root = project({**CLEAN, "PRD.md": "# PRD\n## Product Type\nCLI\n\n" + style + "\n**FR-2**: Redirect\n\n- **NFR-1**: Fast\n- **NFR-2**: Safe\n"})
            run(root, "--accept")
            edit(root, "PRD.md", "never", "always")
            self.assertIn("FR-1 in PRD.md was reworded", run(root)[1], style)

    def test_adding_a_requirement_does_not_touch_the_one_before_it(self):
        root = project({**CLEAN, "PRD.md": CLEAN["PRD.md"].replace("## Non-Functional", "\n        Should:\n        ## Non-Functional")})
        run(root, "--accept")
        edit(root, "PRD.md", "- **FR-2**: Redirect to the original URL\n", "- **FR-2**: Redirect to the original URL\n- **FR-3**: List links\n")
        self.assertNotIn("reworded", run(root)[1])

    def test_a_renamed_criteria_heading_is_reported_once(self):
        root = built_project()
        edit(root, "RFCs/RFC-001-Core.md", "## Acceptance criteria", "## What it does")
        code, out = run(root)
        self.assertEqual(code, 1, out)
        self.assertIn("RFC-001 had numbered acceptance criteria and has none now", out)
        self.assertNotIn("no longer cites", out)
        self.assertIn("1 failure(s)", out)
        for heading in ("Kabul kriterleri", "Criterios de aceptaci\u00f3n", "\u9a8c\u6536\u6807\u51c6", "\u53d7\u3051\u5165\u308c\u57fa\u6e96", "\uc778\uc218 \uae30\uc900"):
            edit(root, "RFCs/RFC-001-Core.md", "## What it does", "## " + heading)
            self.assertEqual(run(root)[0], 0, heading)
            edit(root, "RFCs/RFC-001-Core.md", "## " + heading, "## What it does")

    def test_a_decorated_status_counts_and_an_unknown_one_is_named(self):
        root = built_project()
        edit(root, "RFCS.md", "Reviewed -- PASS", "\u2705 **Reviewed**")
        edit(root, "RFCs/RFC-001-Core.md", "returns 201", "returns 200")
        self.assertIn("FAIL  RFC-001 is marked as built", run(root)[1])
        edit(root, "RFCS.md", "\u2705 **Reviewed**", "Live")
        self.assertIn("gives RFC-001 the status 'Live', which nothing here knows", run(root)[1])

    def test_a_moved_criterion_number_is_said_to_have_moved(self):
        root = built_project()
        edit(root, "RFCs/RFC-001-Core.md", "1. A valid URL returns 201 with a code\n2. An invalid", "1. Something new\n2. A valid URL returns 201 with a code\n3. An invalid")
        self.assertIn("1: the old text is now number 2", run(root)[1])

    def test_a_nested_project_keeps_its_own_tags(self):
        root = built_project()
        for name, text in (("services/billing/PRD.md", "# PRD\n"), ("services/billing/test_b.py", "# RFC-001#40\n")):
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            (root / name).write_text(text, encoding="utf-8")
        self.assertEqual(run(root)[0], 0, run(root)[1])

    def test_tests_can_live_outside_the_spec_folder(self):
        root = built_project()
        (root / "spec").mkdir()
        for name in [n for n in CLEAN if "/" not in n] + ["RFCs", "reviews", "trace-lock.json"]:
            (root / name).rename(root / "spec" / name)
        edit(root, "spec/RFCs/RFC-001-Core.md", "returns 201", "returns 200")
        self.assertIn("tests: ../tests/test_core.py:1", run(root / "spec", "--tests", str(root / "tests"))[1])
        self.assertEqual(run(root / "spec", "--tests", str(root / "nowhere"))[0], 2)

    def test_a_file_name_cannot_write_a_log_command(self):
        root = built_project()
        try:
            (root / "x\n::error::injected.py").write_text("# RFC-001#99\n", encoding="utf-8")
        except OSError:
            self.skipTest("this file system refuses the name")
        self.assertNotIn("\n::error", run(root)[1])

    def test_a_change_at_the_end_of_text_without_spaces_is_shown(self):
        long = "\u77ed" * 500
        root = project({**CLEAN, "PRD.md": CLEAN["PRD.md"].replace("Create a short link", long + "\u4e0d\u662f\u9519\u8bef")})
        run(root, "--accept")
        edit(root, "PRD.md", "\u4e0d\u662f\u9519\u8bef", "\u662f\u9519\u8bef")
        out = run(root)[1]
        self.assertIn("\u77ed\u4e0d\u662f\u9519\u8bef\n", out)

    def test_a_removed_criterion_needs_no_test_row(self):
        root = built_project()
        edit(root, "RFCs/RFC-001-Core.md", "   and stores nothing\n", "   and stores nothing\n3. (removed) Logs it\n")
        self.assertNotIn("has no row", run(root)[1])

    def test_accepting_an_id_that_is_gone_and_one_of_its_links(self):
        root = built_project()
        text = (root / "FEATURES.md").read_text(encoding="utf-8")
        (root / "FEATURES.md").write_text("".join(l for l in text.splitlines(True) if "| F1 |" not in l), encoding="utf-8")
        code, out = run(root, "--accept", "F1", "F1:FR-1", "RFC-001:F1")
        self.assertEqual(code, 0, out)

    def test_a_wrong_id_is_named(self):
        code, out = run(built_project(), "--accept", "f8:fr-3")
        self.assertEqual(code, 2)
        self.assertIn("not an option, a folder or an ID such as F8, RFC-003 or F8:FR-3: f8:fr-3", out)

    def test_new_work_is_a_warning_until_recorded(self):
        root = built_project()
        edit(root, "FEATURES.md", "| F3 |", "| F4 | List links | Could | FR-1 | Low | lists |\n| F3 |")
        code, out = run(root)
        self.assertEqual(code, 0, out)
        self.assertIn("not recorded in trace-lock.json yet: F4", out)
        run(root, "--accept")
        self.assertNotIn("not recorded", run(root)[1])

    def test_impact_lists_everything_downstream_and_changes_nothing(self):
        root = built_project()
        before = (root / "trace-lock.json").read_text()
        code, out = run(root, "--impact", "FR-1")
        self.assertEqual(code, 0, out)
        self.assertIn("FR-1: F1, RFC-001, CODE-001, TESTS-001\n  only through an RFC that builds on another: RFC-002", out)
        self.assertIn("tests: tests/test_core.py", out)
        self.assertEqual((root / "trace-lock.json").read_text(), before)

    def test_a_tag_for_a_missing_criterion_fails(self):
        root = built_project()
        edit(root, "tests/test_core.py", "RFC-001#2", "RFC-001#9")
        out = run(root)[1]
        self.assertIn("names RFC-001#9, but RFC-001 has no criterion 9", out)
        self.assertIn("no test names criteria 2", out)

    def test_the_script_copied_into_a_project_is_not_read_as_a_test(self):
        root = built_project()
        (root / "scripts").mkdir()
        (root / "scripts" / "trace-check.py").write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
        self.assertEqual(run(root)[0], 0, run(root)[1])

    def test_windows_line_endings_are_not_changes(self):
        root = built_project()
        for path in root.rglob("*.md"):
            path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assertEqual(run(root)[0], 0, run(root)[1])

    def test_plan_rows_may_name_ranges_and_lists(self):
        root = built_project()
        edit(root, "TEST-STRATEGY.md", "| AC 1: creates | post | unit |\n| 2 | bad url | unit |", "| AC 1-2 | both | unit |")
        self.assertEqual(run(root)[0], 0, run(root)[1])
        edit(root, "TEST-STRATEGY.md", "| AC 1-2 |", "| 1, 2 and 7 |")
        self.assertIn("plans a test for RFC-001 criterion 7, which does not exist", run(root)[1])


if __name__ == "__main__":
    unittest.main()
